"""Tests des intersections utilisées par le picking 3D."""
import unittest
from engine.editor.picking import ray_aabb_distance
from engine.math import Vector3

class RayAABBTests(unittest.TestCase):
    def test_ray_hits_box(self):
        distance = ray_aabb_distance(Vector3(0,0,5), Vector3(0,0,-1), Vector3(-1,-1,-1), Vector3(1,1,1))
        self.assertAlmostEqual(distance, 4.0)

    def test_ray_misses_box(self):
        self.assertIsNone(ray_aabb_distance(Vector3(3,0,5), Vector3(0,0,-1), Vector3(-1,-1,-1), Vector3(1,1,1)))

    def test_ray_inside_box_returns_zero(self):
        self.assertEqual(ray_aabb_distance(Vector3.ZERO, Vector3(1,0,0), Vector3(-1,-1,-1), Vector3(1,1,1)), 0.0)

    def test_parallel_ray_outside_slab_misses(self):
        self.assertIsNone(ray_aabb_distance(Vector3(2,0,5), Vector3(0,0,-1), Vector3(-1,-1,-1), Vector3(1,1,1)))

    def test_zero_direction_is_rejected(self):
        with self.assertRaises(ValueError):
            ray_aabb_distance(Vector3.ZERO, Vector3.ZERO, Vector3.ONE, Vector3.ONE)

if __name__ == "__main__":
    unittest.main()
