"""Navigation multi-niveaux construite à partir des colliders de scène.

Le bake actuel est une grille XZ multi-couches dérivée des BoxColliderComponent
marqués NavigationSurfaceComponent. Ce n'est pas encore un navmesh polygonal
issu des triangles des MeshComponent.
"""
from __future__ import annotations

from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass
import heapq
import math
import threading

from engine.math import Vector3
from engine.physics.components import BoxColliderComponent, RigidBodyComponent
from engine.scene.component import Component


def _finite(value, label, minimum=None, maximum=None):
    if isinstance(value, bool):
        raise ValueError(f"{label} doit être un nombre fini.")
    result = float(value)
    if not math.isfinite(result):
        raise ValueError(f"{label} doit être un nombre fini.")
    if minimum is not None and result < minimum:
        raise ValueError(f"{label} est trop petit.")
    if maximum is not None and result > maximum:
        raise ValueError(f"{label} est trop grand.")
    return result


class NavigationSurfaceComponent(Component):
    """Marque un BoxCollider comme surface marchable."""

    def __init__(self, region_id="default", *, max_slope_degrees=45.0):
        super().__init__()
        region = str(region_id).strip()
        if not region or len(region) > 64:
            raise ValueError("region_id doit contenir 1 à 64 caractères.")
        self.region_id = region
        self.max_slope_degrees = _finite(max_slope_degrees, "La pente maximale", 0.0, 89.0)


class NavigationObstacleComponent(Component):
    """Obstacle de navigation explicite ; dynamique déclenche une invalidation locale."""

    def __init__(self, *, dynamic=True):
        super().__init__()
        if not isinstance(dynamic, bool):
            raise TypeError("dynamic doit être booléen.")
        self.dynamic = dynamic


class NavigationLinkComponent(Component):
    """Lien de navigation explicite (porte, saut, escalier spécial, ascenseur)."""

    def __init__(self, start: Vector3, end: Vector3, *, bidirectional=True,
                 cost=1.0, link_id=""):
        super().__init__()
        if not isinstance(start, Vector3) or not isinstance(end, Vector3):
            raise TypeError("Les extrémités d'un lien doivent être des Vector3.")
        if not all(math.isfinite(v) for v in start.to_tuple() + end.to_tuple()):
            raise ValueError("Les extrémités du lien doivent être finies.")
        if not isinstance(bidirectional, bool):
            raise TypeError("bidirectional doit être booléen.")
        self.start, self.end = start, end
        self.bidirectional = bidirectional
        self.cost = _finite(cost, "Le coût du lien", 0.01, 100000.0)
        self.link_id = str(link_id)[:64]


@dataclass(frozen=True, slots=True)
class _Surface:
    object_id: str
    minimum_x: float
    maximum_x: float
    top: float
    minimum_z: float
    maximum_z: float
    region_id: str
    max_slope_degrees: float


@dataclass(frozen=True, slots=True)
class _Obstacle:
    object_id: str
    minimum_x: float
    maximum_x: float
    minimum_y: float
    maximum_y: float
    minimum_z: float
    maximum_z: float


@dataclass(frozen=True, order=True, slots=True)
class _Node:
    x: int
    z: int
    layer: int


@dataclass(frozen=True, slots=True)
class _Bake:
    surfaces: tuple[_Surface, ...]
    obstacles: tuple[_Obstacle, ...]
    nodes: frozenset[_Node]
    heights: dict[_Node, float]
    regions: dict[_Node, str]
    adjacency: dict[_Node, tuple[tuple[_Node, float], ...]]
    links: tuple[tuple[Vector3, Vector3, bool, float], ...]


class NavigationWorld:
    """Bake de navigation multi-étages, requêtes A*, cache et API asynchrone.

    Les surfaces sont des BoxColliderComponent avec NavigationSurfaceComponent.
    Les autres colliders bloquent les agents lorsqu'ils intersectent leur volume
    vertical. Les changements de géométrie se propagent par rebuild(); les
    obstacles runtime peuvent être ajoutés/retirés sans rebaker les surfaces.
    """

    def __init__(self, scene, *, cell_size=0.5, agent_radius=0.25,
                 agent_height=1.8, max_step_height=0.45, max_slope_degrees=45.0,
                 max_workers=2):
        from engine.scene.scene import Scene
        if not isinstance(scene, Scene):
            raise TypeError("NavigationWorld attend une Scene.")
        self.scene = scene
        self.cell_size = _finite(cell_size, "cell_size", 0.1, 5.0)
        self.agent_radius = _finite(agent_radius, "agent_radius", 0.0, 5.0)
        self.agent_height = _finite(agent_height, "agent_height", 0.1, 10.0)
        self.max_step_height = _finite(max_step_height, "max_step_height", 0.0, 5.0)
        self.max_slope_degrees = _finite(max_slope_degrees, "max_slope_degrees", 0.0, 89.0)
        if isinstance(max_workers, bool) or not isinstance(max_workers, int) or not 1 <= max_workers <= 8:
            raise ValueError("max_workers doit être compris entre 1 et 8.")
        self._executor = ThreadPoolExecutor(max_workers=max_workers, thread_name_prefix="horror-nav")
        self._lock = threading.RLock()
        self._cache = {}
        self._dynamic_obstacles = {}
        self._revision = 0
        self._bake = self._build_bake()
        self._closed = False

    @property
    def revision(self):
        return self._revision

    @property
    def node_count(self):
        return len(self._bake.nodes)

    @staticmethod
    def _bounds(obj, collider):
        matrix = obj.world_matrix()
        rows = matrix.rows
        scale = Vector3(*(math.sqrt(sum(rows[r][c] ** 2 for r in range(3))) for c in range(3)))
        center = matrix.transform_point(collider.offset)
        half = Vector3(collider.size.x * scale.x * .5,
                       collider.size.y * scale.y * .5,
                       collider.size.z * scale.z * .5)
        return (center.x-half.x, center.x+half.x, center.y-half.y,
                center.y+half.y, center.z-half.z, center.z+half.z)

    def _build_bake(self):
        surfaces, obstacles, links = [], [], []
        for obj in self.scene.iter_objects():
            if not obj.active:
                continue
            collider = obj.get_component(BoxColliderComponent)
            surface = obj.get_component(NavigationSurfaceComponent)
            obstacle = obj.get_component(NavigationObstacleComponent)
            link = obj.get_component(NavigationLinkComponent)
            if link is not None and link.enabled:
                start = obj.world_matrix().transform_point(link.start)
                end = obj.world_matrix().transform_point(link.end)
                links.append((start, end, link.bidirectional, link.cost))
            if collider is None or not collider.enabled or collider.is_trigger:
                continue
            bounds = self._bounds(obj, collider)
            low_x, high_x, low_y, high_y, low_z, high_z = bounds
            if surface is not None and surface.enabled:
                surfaces.append(_Surface(obj.id, low_x, high_x, high_y, low_z, high_z,
                                          surface.region_id, surface.max_slope_degrees))
            elif obstacle is not None and obstacle.enabled:
                obstacles.append(_Obstacle(obj.id, low_x, high_x, low_y, high_y, low_z, high_z))
            elif obj.get_component(RigidBodyComponent) is not None:
                obstacles.append(_Obstacle(obj.id, low_x, high_x, low_y, high_y, low_z, high_z))
        nodes, heights, regions = set(), {}, {}
        for layer, surface in enumerate(surfaces):
            ix0 = math.floor(surface.minimum_x / self.cell_size)
            ix1 = math.ceil(surface.maximum_x / self.cell_size)
            iz0 = math.floor(surface.minimum_z / self.cell_size)
            iz1 = math.ceil(surface.maximum_z / self.cell_size)
            for x in range(ix0, ix1):
                for z in range(iz0, iz1):
                    px, pz = (x + .5) * self.cell_size, (z + .5) * self.cell_size
                    if not (surface.minimum_x <= px <= surface.maximum_x and
                            surface.minimum_z <= pz <= surface.maximum_z):
                        continue
                    node = _Node(x, z, layer)
                    nodes.add(node)
                    heights[node] = surface.top
                    regions[node] = surface.region_id
        obstacles = tuple(obstacles)
        adjacency = {node: [] for node in nodes}
        offsets = ((1, 0), (-1, 0), (0, 1), (0, -1),
                   (1, 1), (1, -1), (-1, 1), (-1, -1))
        for node in nodes:
            for dx, dz in offsets:
                neighbor = _Node(node.x + dx, node.z + dz, node.layer)
                if neighbor not in nodes:
                    continue
                height_delta = abs(heights[neighbor] - heights[node])
                if height_delta > self.max_step_height:
                    continue
                distance = self.cell_size * (math.sqrt(2.0) if dx and dz else 1.0)
                slope = math.degrees(math.atan2(height_delta, distance))
                surface = surfaces[node.layer]
                if slope > min(self.max_slope_degrees, surface.max_slope_degrees):
                    continue
                px, pz = (neighbor.x + .5) * self.cell_size, (neighbor.z + .5) * self.cell_size
                floor_y = max(heights[node], heights[neighbor])
                if self._blocked(px, pz, floor_y, obstacles):
                    continue
                if dx and dz:
                    side_a, side_b = _Node(node.x + dx, node.z, node.layer), _Node(node.x, node.z + dz, node.layer)
                    if side_a not in nodes or side_b not in nodes:
                        continue
                    side_a_pos = ((side_a.x+.5)*self.cell_size, (side_a.z+.5)*self.cell_size)
                    side_b_pos = ((side_b.x+.5)*self.cell_size, (side_b.z+.5)*self.cell_size)
                    if (self._blocked(*side_a_pos, max(heights[node], heights[side_a]), obstacles) or
                        self._blocked(*side_b_pos, max(heights[node], heights[side_b]), obstacles)):
                        continue
                adjacency[node].append((neighbor, distance + height_delta))
        return _Bake(tuple(surfaces), obstacles, frozenset(nodes), heights, regions,
                     {key: tuple(value) for key, value in adjacency.items()}, tuple(links))

    def _blocked(self, x, z, floor_y, obstacles, extra=()):
        radius = self.agent_radius
        for item in tuple(obstacles) + tuple(extra):
            if (x + radius > item.minimum_x and x - radius < item.maximum_x and
                z + radius > item.minimum_z and z - radius < item.maximum_z and
                item.maximum_y > floor_y + 0.02 and
                item.minimum_y < floor_y + self.agent_height):
                return True
        return False

    def rebuild(self):
        """Reconstruit depuis les colliders et invalide tous les chemins mémorisés."""
        with self._lock:
            self._ensure_open()
            self._bake = self._build_bake()
            self._revision += 1
            self._cache.clear()
            return self.node_count

    def add_dynamic_obstacle(self, obstacle_id, minimum: Vector3, maximum: Vector3):
        if not isinstance(obstacle_id, str) or not obstacle_id.strip():
            raise ValueError("obstacle_id ne peut pas être vide.")
        if not isinstance(minimum, Vector3) or not isinstance(maximum, Vector3):
            raise TypeError("Les bornes doivent être des Vector3.")
        if not all(math.isfinite(v) for v in minimum.to_tuple()+maximum.to_tuple()):
            raise ValueError("Les bornes doivent être finies.")
        if any(a >= b for a, b in zip(minimum.to_tuple(), maximum.to_tuple())):
            raise ValueError("Chaque minimum doit être inférieur au maximum.")
        item = _Obstacle(obstacle_id, minimum.x, maximum.x, minimum.y, maximum.y,
                         minimum.z, maximum.z)
        with self._lock:
            self._ensure_open()
            previous = self._dynamic_obstacles.get(obstacle_id)
            self._dynamic_obstacles[obstacle_id] = item
            if previous is not None:
                self._invalidate_bounds(previous)
            self._invalidate_bounds(item)

    def remove_dynamic_obstacle(self, obstacle_id):
        with self._lock:
            self._ensure_open()
            item = self._dynamic_obstacles.pop(obstacle_id, None)
            if item is None:
                return False
            self._invalidate_bounds(item)
            return True

    def _invalidate_bounds(self, item):
        self._revision += 1
        radius = self.agent_radius + self.cell_size
        for key, route in tuple(self._cache.items()):
            points = (key[0], key[1], *route)
            if not route or any(item.minimum_x-radius <= point.x <= item.maximum_x+radius and
                   item.minimum_z-radius <= point.z <= item.maximum_z+radius
                   for point in points):
                self._cache.pop(key, None)

    def _nearest_node(self, position):
        best, distance = None, math.inf
        for node in self._bake.nodes:
            px, pz = (node.x+.5)*self.cell_size, (node.z+.5)*self.cell_size
            dy = self._bake.heights[node] - position.y
            d2 = (px-position.x)**2 + (pz-position.z)**2 + dy*dy*2.0
            if d2 < distance:
                best, distance = node, d2
        return best if distance <= max(4.0, self.max_step_height**2+1.0) else None

    def _path(self, start, goal, allowed_regions=None):
        bake = self._bake
        source, target = self._nearest_node(start), self._nearest_node(goal)
        if source is None or target is None:
            return []
        if allowed_regions is not None and (bake.regions[source] not in allowed_regions or bake.regions[target] not in allowed_regions):
            return []
        extra = tuple(self._dynamic_obstacles.values())
        if self._blocked((source.x+.5)*self.cell_size, (source.z+.5)*self.cell_size,
                         bake.heights[source], bake.obstacles, extra):
            return []
        if self._blocked((target.x+.5)*self.cell_size, (target.z+.5)*self.cell_size,
                         bake.heights[target], bake.obstacles, extra):
            return []
        links = []
        for a, b, bidirectional, cost in bake.links:
            na, nb = self._nearest_node(a), self._nearest_node(b)
            if na is not None and nb is not None:
                links.append((na, nb, cost))
                if bidirectional:
                    links.append((nb, na, cost))
        queue = [(0.0, 0.0, source)]
        came, costs = {}, {source: 0.0}
        while queue:
            _, current_cost, current = heapq.heappop(queue)
            if current_cost != costs.get(current):
                continue
            if current == target:
                route = []
                while current != source:
                    route.append(Vector3((current.x+.5)*self.cell_size,
                                         bake.heights[current],
                                         (current.z+.5)*self.cell_size))
                    current = came[current]
                return list(reversed(route))
            edges = list(bake.adjacency.get(current, ()))
            edges.extend((b, cost) for a, b, cost in links if a == current)
            for neighbor, edge_cost in edges:
                if allowed_regions is not None and bake.regions[neighbor] not in allowed_regions:
                    continue
                px, pz = (neighbor.x+.5)*self.cell_size, (neighbor.z+.5)*self.cell_size
                if self._blocked(px, pz, bake.heights[neighbor], bake.obstacles, extra):
                    continue
                step = edge_cost + abs(bake.heights[neighbor]-bake.heights[current])
                candidate = current_cost + step
                if candidate < costs.get(neighbor, math.inf):
                    costs[neighbor] = candidate
                    came[neighbor] = current
                    heuristic = 0.0 if links else math.dist(
                        (px, bake.heights[neighbor], pz), (goal.x, goal.y, goal.z)
                    )
                    heapq.heappush(queue, (candidate+heuristic, candidate, neighbor))
        return []

    def find_path(self, start: Vector3, goal: Vector3, *, use_cache=True, allowed_regions=None):
        if not isinstance(start, Vector3) or not isinstance(goal, Vector3):
            raise TypeError("start et goal doivent être des Vector3.")
        if not all(math.isfinite(v) for v in start.to_tuple()+goal.to_tuple()):
            raise ValueError("Les positions doivent être finies.")
        if allowed_regions is not None:
            if isinstance(allowed_regions, str):
                allowed_regions = (allowed_regions,)
            else:
                allowed_regions = tuple(allowed_regions)
            if not allowed_regions or any(not isinstance(item, str) or not item.strip() for item in allowed_regions):
                raise ValueError("allowed_regions doit contenir des identifiants non vides.")
            allowed_regions = tuple(sorted(set(allowed_regions)))
        with self._lock:
            self._ensure_open()
            key = (start, goal, allowed_regions)
            if use_cache and key in self._cache:
                return list(self._cache[key])
            result = self._path(start, goal, allowed_regions)
            if use_cache:
                self._cache[key] = tuple(result)
            return result

    def find_path_async(self, start: Vector3, goal: Vector3, *, use_cache=True, allowed_regions=None) -> Future:
        with self._lock:
            self._ensure_open()
        return self._executor.submit(self.find_path, start, goal, use_cache=use_cache, allowed_regions=allowed_regions)

    def _ensure_open(self):
        if self._closed:
            raise RuntimeError("NavigationWorld est fermé.")

    def close(self, wait=True):
        with self._lock:
            if self._closed:
                return
            self._closed = True
            self._cache.clear()
        self._executor.shutdown(wait=wait, cancel_futures=True)

    def __enter__(self):
        self._ensure_open()
        return self

    def __exit__(self, *_):
        self.close()
