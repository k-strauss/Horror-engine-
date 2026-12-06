import unittest

from engine.gameplay.navigation import NavigationGrid
from engine.gameplay.native_navigation import available
from engine.math import Vector3


class NativeNavigationAdapterTests(unittest.TestCase):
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

    def test_native_backend_is_optional(self):
        self.assertIsInstance(available(), bool)


if __name__ == "__main__":
    unittest.main()
