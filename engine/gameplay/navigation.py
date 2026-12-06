"""Grille de navigation XZ et recherche A* (backend C++ facultatif)."""
from __future__ import annotations
import heapq
import math
from engine.math import Vector3
from .native_navigation import find_path as _native_find_path


class NavigationGrid:
    """Grille régulière XZ. Les cellules bloquées représentent les obstacles."""
    def __init__(self, origin=Vector3.ZERO, width=64, depth=64, cell_size=1.0, blocked_cells=()):
        if not isinstance(origin, Vector3):
            raise TypeError("origin doit être un Vector3.")
        if isinstance(width, bool) or isinstance(depth, bool) or not isinstance(width, int) or not isinstance(depth, int) or not 1 <= width <= 512 or not 1 <= depth <= 512:
            raise ValueError("Dimensions de grille invalides (1 à 512).")
        cell_size = float(cell_size)
        if not math.isfinite(cell_size) or not .1 <= cell_size <= 20:
            raise ValueError("cell_size doit être entre 0,1 et 20.")
        self.origin, self.width, self.depth, self.cell_size = origin, width, depth, cell_size
        self.blocked = set()
        for x, z in blocked_cells:
            self.set_blocked(x, z)

    def set_blocked(self, x, z, blocked=True):
        if isinstance(x, bool) or isinstance(z, bool) or not isinstance(x, int) or not isinstance(z, int) or not self.contains((x, z)):
            raise ValueError("Cellule hors de la grille.")
        if blocked:
            self.blocked.add((x, z))
        else:
            self.blocked.discard((x, z))

    def contains(self, cell):
        return 0 <= cell[0] < self.width and 0 <= cell[1] < self.depth

    def world_to_cell(self, position):
        return (math.floor((position.x - self.origin.x) / self.cell_size),
                math.floor((position.z - self.origin.z) / self.cell_size))

    def cell_to_world(self, cell, y=0):
        return Vector3(self.origin.x + (cell[0] + .5) * self.cell_size, y,
                       self.origin.z + (cell[1] + .5) * self.cell_size)

    def find_path(self, start, goal):
        src, dst = self.world_to_cell(start), self.world_to_cell(goal)
        if not self.contains(src) or not self.contains(dst) or src in self.blocked or dst in self.blocked:
            return []
        if src == dst:
            return []

        # Native C++ backend is optional; Python remains the reference fallback.
        native_path = _native_find_path(self.width, self.depth, self.blocked, src, dst)
        if native_path is not None:
            return [self.cell_to_world(cell, goal.y) for cell in native_path]

        heuristic = lambda cell: abs(cell[0] - dst[0]) + abs(cell[1] - dst[1])
        queue = [(heuristic(src), 0, src)]
        came_from, costs = {}, {src: 0}
        while queue:
            _, cost, current = heapq.heappop(queue)
            if cost != costs.get(current):
                continue
            if current == dst:
                cells = []
                while current != src:
                    cells.append(current)
                    current = came_from[current]
                return [self.cell_to_world(cell, goal.y) for cell in reversed(cells)]
            for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                neighbor = (current[0] + dx, current[1] + dz)
                if not self.contains(neighbor) or neighbor in self.blocked:
                    continue
                new_cost = cost + 1
                if new_cost < costs.get(neighbor, math.inf):
                    costs[neighbor] = new_cost
                    came_from[neighbor] = current
                    heapq.heappush(queue, (new_cost + heuristic(neighbor), new_cost, neighbor))
        return []
