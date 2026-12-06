"""Tests des calculs de shadow mapping sans contexte OpenGL."""
import unittest

from engine.math import Matrix4, Vector3
from engine.renderer.shadows import directional_shadow_matrix
from engine.renderer import MeshRenderer


class DirectionalShadowMatrixTests(unittest.TestCase):
    def test_matrix_is_finite_and_projects_target_inside_clip_volume(self):
        matrix = directional_shadow_matrix(Vector3(-0.4, -1.0, -0.3), Vector3(2, 1, -3), 30.0)
        self.assertIsInstance(matrix, Matrix4)
        clip = matrix.transform_point(Vector3(2, 1, -3))
        self.assertTrue(all(-1.0 <= value <= 1.0 for value in clip.to_tuple()))

    def test_vertical_light_uses_a_non_parallel_up_vector(self):
        matrix = directional_shadow_matrix(Vector3(0, -1, 0), extent=20.0)
        self.assertTrue(all(abs(value) < 1e6 for row in matrix.rows for value in row))

    def test_renderer_exposes_enabled_dynamic_shadow_defaults(self):
        renderer = MeshRenderer()
        self.assertTrue(renderer.shadows_enabled)
        self.assertEqual(renderer.shadow_resolution, 2048)
        self.assertFalse(renderer.initialized)

    def test_invalid_direction_target_and_extent_are_rejected(self):
        with self.assertRaises(ValueError):
            directional_shadow_matrix(Vector3.ZERO)
        with self.assertRaises(ValueError):
            directional_shadow_matrix(Vector3(float("nan"), 0, 0))
        with self.assertRaises(ValueError):
            directional_shadow_matrix(Vector3(1e308, 1e308, 1e308))
        with self.assertRaises(ValueError):
            directional_shadow_matrix(Vector3(0, -1, 0), target=Vector3(float("inf"), 0, 0))
        with self.assertRaises(ValueError):
            directional_shadow_matrix(Vector3(0, -1, 0), extent=0)
        with self.assertRaises(ValueError):
            directional_shadow_matrix(Vector3(0, -1, 0), extent=float("nan"))


if __name__ == "__main__":
    unittest.main()
