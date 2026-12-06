"""Grille de navigation XZ et recherche A* (backend C++ facultatif)."""
from __future__ import annotations

import heapq
import math

from engine.math import Vector3
from .native_navigation import find_path as _native_find_path


class NavigationGrid:
    """Grille régulière XZ avec obstacles et coûts de traversée configurables."""

    def __init__(self, origin=Vector3.ZERO, width=64, depth=64, cell_size=1.0,
                 blocked_cells=(), cell_costs=None):
        if not isinstance(origin, Vector3):
            raise TypeError("origin doit être un Vector3.")
        if (isinstance(width, bool) or isinstance(depth, bool) or
                not isinstance(width, int) or not isinstance(depth, int) or
                not 1 <= width <= 512 or not 1 <= depth <= 512):
            raise ValueError("Dimensions de grille invalides (1 à 512).")
        cell_size = float(cell_size)
        if not math.isfinite(cell_size) or not .1 <= cell_size <= 20:
            raise ValueError("cell_size doit être entre 0,1 et 20.")
        self.origin, self.width, self.depth, self.cell_size = origin, width, depth, cell_size
        self.blocked = set()
        self.costs = {}
        for x, z in blocked_cells:
            self.set_blocked(x, z)
        for (x, z), cost in (cell_costs or {}).items():
            self.set_cost(x, z, cost)

    def set_blocked(self, x, z, blocked=True):
        if (isinstance(x, bool) or isinstance(z, bool) or
                not isinstance(x, int) or not isinstance(z, int) or
                not self.contains((x, z))):
            raise ValueError("Cellule hors de la grille.")
        if blocked:
            self.blocked.add((x, z))
        else:
            self.blocked.discard((x, z))

    def set_cost(self, x, z, cost):
        if (isinstance(x, bool) or isinstance(z, bool) or
                not isinstance(x, int) or not isinstance(z, int) or
                not self.contains((x, z))):
            raise ValueError("Cellule hors de la grille.")
        value = float(cost)
        if not math.isfinite(value) or not 1.0 <= value <= 1000.0:
            raise ValueError("Le coût doit être fini et compris entre 1 et 1000.")
        if value == 1.0:
            self.costs.pop((x, z), None)
        else:
            self.costs[(x, z)] = value

    def contains(self, cell):
        return 0 <= cell[0] < self.width and 0 <= cell[1] < self.depth

    def world_to_cell(self, position):
        return (math.floor((position.x - self.origin.x) / self.cell_size),
                math.floor((position.z - self.origin.z) / self.cell_size))

    def cell_to_world(self, cell, y=0):
        return Vector3(self.origin.x + (cell[0] + .5) * self.cell_size, y,
                       self.origin.z + (cell[1] + .5) * self.cell_size)

    def find_path(self, start, goal, allow_diagonal=False,
                  prevent_corner_cutting=True, diagonal_cost=math.sqrt(2)):
        """Return world-space cell centers, excluding start and including goal."""
        if not isinstance(allow_diagonal, bool) or not isinstance(prevent_corner_cutting, bool):
            raise TypeError("Les options de déplacement doivent être booléennes.")
        diagonal_cost = float(diagonal_cost)
        if not math.isfinite(diagonal_cost) or not 1.0 <= diagonal_cost <= 1000.0:
            raise ValueError("diagonal_cost doit être fini et compris entre 1 et 1000.")
        src, dst = self.world_to_cell(start), self.world_to_cell(goal)
        if not self.contains(src) or not self.contains(dst) or src in self.blocked or dst in self.blocked:
            return []
        if src == dst:
            return []

        native_path = _native_find_path(
            self.width, self.depth, self.blocked, src, dst, self.costs,
            allow_diagonal, prevent_corner_cutting, diagonal_cost,
        )
        if native_path is not None:
            return [self.cell_to_world(cell, goal.y) for cell in native_path]

        def heuristic(cell):
            dx, dz = abs(cell[0] - dst[0]), abs(cell[1] - dst[1])
            if not allow_diagonal:
                return dx + dz
            diagonal_steps = min(dx, dz)
            return diagonal_steps * min(diagonal_cost, 2.0) + max(dx, dz) - diagonal_steps

        queue = [(heuristic(src), 0.0, src[1], src[0], src)]
        came_from, costs = {}, {src: 0.0}
        offsets = ((1, 0), (-1, 0), (0, 1), (0, -1))
        if allow_diagonal:
            offsets += ((1, 1), (1, -1), (-1, 1), (-1, -1))
        while queue:
            _, cost, _, _, current = heapq.heappop(queue)
            if cost != costs.get(current):
                continue
            if current == dst:
                cells = []
                while current != src:
                    cells.append(current)
                    current = came_from[current]
                return [self.cell_to_world(cell, goal.y) for cell in reversed(cells)]
            for dx, dz in offsets:
                neighbor = (current[0] + dx, current[1] + dz)
                if not self.contains(neighbor) or neighbor in self.blocked:
                    continue
                diagonal = dx != 0 and dz != 0
                if diagonal and prevent_corner_cutting:
                    if ((current[0] + dx, current[1]) in self.blocked or
                            (current[0], current[1] + dz) in self.blocked):
                        continue
                distance = diagonal_cost if diagonal else 1.0
                new_cost = cost + distance * self.costs.get(neighbor, 1.0)
                if new_cost < costs.get(neighbor, math.inf):
                    costs[neighbor] = new_cost
                    came_from[neighbor] = current
                    heapq.heappush(queue, (new_cost + heuristic(neighbor), new_cost,
                                           neighbor[1], neighbor[0], neighbor))
        return []
