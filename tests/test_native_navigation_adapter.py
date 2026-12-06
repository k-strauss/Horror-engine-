import math
import unittest

from engine.gameplay.navigation import NavigationGrid
from engine.gameplay.native_navigation import available
from engine.math import Vector3


class NativeNavigationAdapterTests(unittest.TestCase):
    def setUp(self):
        self.start = Vector3(0.5, 0, 1.5)
        self.goal = Vector3(4.5, 0, 1.5)

    def test_path_avoids_blocked_cells(self):
        grid = NavigationGrid(width=8, depth=8)
        grid.set_blocked(3, 3)
        path = grid.find_path(Vector3(0.5, 0, 3.5), Vector3(7.5, 0, 3.5))
        self.assertTrue(path)
        self.assertTrue(all(grid.world_to_cell(point) != (3, 3) for point in path))
        self.assertEqual(grid.world_to_cell(path[-1]), (7, 3))

    def test_rejects_blocked_start_and_goal(self):
        grid = NavigationGrid(width=4, depth=4, blocked_cells={(0, 0), (3, 3)})
        self.assertEqual(grid.find_path(Vector3(0.5, 0, 0.5), Vector3(2.5, 0, 2.5)), [])
        self.assertEqual(grid.find_path(Vector3(1.5, 0, 1.5), Vector3(3.5, 0, 3.5)), [])

    def test_weighted_terrain_selects_lower_cost_detour(self):
        grid = NavigationGrid(width=5, depth=3)
        for x in range(1, 4):
            grid.set_cost(x, 1, 20)
        path = grid.find_path(self.start, self.goal)
        self.assertTrue(path)
        self.assertTrue(all(
            grid.world_to_cell(point) not in {(1, 1), (2, 1), (3, 1)}
            for point in path
        ))

    def test_diagonal_and_corner_cutting_options(self):
        grid = NavigationGrid(width=3, depth=3, blocked_cells={(1, 0), (0, 1)})
        self.assertEqual(grid.find_path(Vector3(.5, 0, .5), Vector3(1.5, 0, 1.5),
                                        allow_diagonal=True), [])
        path = grid.find_path(Vector3(.5, 0, .5), Vector3(1.5, 0, 1.5),
                              allow_diagonal=True, prevent_corner_cutting=False)
        self.assertEqual(len(path), 1)

    def test_expensive_diagonals_use_cardinal_route(self):
        grid = NavigationGrid(width=3, depth=3)
        path = grid.find_path(Vector3(.5, 0, .5), Vector3(1.5, 0, 1.5),
                              allow_diagonal=True, diagonal_cost=3.0)
        self.assertEqual(len(path), 2)

    def test_invalid_costs_are_rejected(self):
        grid = NavigationGrid(width=3, depth=3)
        with self.assertRaises(ValueError):
            grid.set_cost(1, 1, 0.5)
        with self.assertRaises(ValueError):
            grid.set_cost(1, 1, float("nan"))

    @unittest.skipUnless(available(), "extension C++ non compilée dans cet environnement")
    def test_native_and_python_backends_return_equivalent_paths(self):
        from unittest.mock import patch
        import engine.gameplay.navigation as navigation_module

        grid = NavigationGrid(width=12, depth=9)
        grid.set_blocked(4, 3)
        grid.set_blocked(4, 4)
        grid.set_cost(6, 2, 5.0)
        start = Vector3(.5, 0, .5)
        goal = Vector3(11.5, 0, 8.5)
        native = [grid.world_to_cell(point) for point in grid.find_path(
            start, goal, allow_diagonal=True, prevent_corner_cutting=True
        )]
        with patch.object(navigation_module, "_native_find_path", return_value=None):
            python = [grid.world_to_cell(point) for point in grid.find_path(
                start, goal, allow_diagonal=True, prevent_corner_cutting=True
            )]
        def path_cost(cells):
            total = 0.0
            previous = (0, 0)
            for cell in cells:
                dx, dz = abs(cell[0] - previous[0]), abs(cell[1] - previous[1])
                self.assertLessEqual(max(dx, dz), 1)
                self.assertNotEqual(cell, previous)
                self.assertNotIn(cell, grid.blocked)
                distance = math.sqrt(2) if dx and dz else 1.0
                total += distance * grid.costs.get(cell, 1.0)
                previous = cell
            return total

        self.assertEqual(native[-1], (11, 8))
        self.assertEqual(python[-1], (11, 8))
        self.assertAlmostEqual(path_cost(native), path_cost(python), places=5)

    def test_native_backend_is_optional(self):
        self.assertIsInstance(available(), bool)


if __name__ == "__main__":
    unittest.main()
