"""Tests des calculs de shadow mapping sans contexte OpenGL."""
import unittest

from engine.math import Matrix4, Vector3
from engine.renderer.shadows import directional_shadow_matrix, point_shadow_matrices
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
        self.assertEqual(renderer.point_shadow_resolution, 1024)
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



class PointShadowMatrixTests(unittest.TestCase):
    def test_builds_six_finite_cubemap_face_matrices(self):
        matrices = point_shadow_matrices(Vector3(2.0, 3.0, -4.0), 0.1, 18.0)
        self.assertEqual(len(matrices), 6)
        for matrix in matrices:
            self.assertIsInstance(matrix, Matrix4)
            self.assertTrue(all(abs(value) < 1e8 for row in matrix.rows for value in row))

    def test_all_six_faces_look_away_from_the_light_position(self):
        position = Vector3(1.0, -2.0, 3.0)
        matrices = point_shadow_matrices(position, 0.1, 12.0)
        directions = (
            Vector3(1, 0, 0), Vector3(-1, 0, 0),
            Vector3(0, 1, 0), Vector3(0, -1, 0),
            Vector3(0, 0, 1), Vector3(0, 0, -1),
        )
        from engine.math import Vector4
        for matrix, direction in zip(matrices, directions):
            clip = matrix.transform_vector4(Vector4(*(position + direction * 2.0).to_tuple(), 1.0))
            self.assertGreater(clip.w, 0.0)

    def test_rejects_invalid_point_light_shadow_parameters(self):
        invalid = (
            (Vector3.ZERO, 0.1, 0.1),
            (Vector3.ZERO, 0.0, 10.0),
            (Vector3.ZERO, 0.1, float("inf")),
            (Vector3(float("nan"), 0, 0), 0.1, 10.0),
        )
        for args in invalid:
            with self.subTest(args=args), self.assertRaises(ValueError):
                point_shadow_matrices(*args)


if __name__ == "__main__":
    unittest.main()
