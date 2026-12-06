"""Tests du chargement et de la conversion des environnements cubemap."""
import unittest

from engine.renderer.environment import (
    cubemap_faces_from_surface,
    direction_to_equirectangular_uv,
    face_direction,
    procedural_cubemap_faces,
)


class FakeSurface:
    def __init__(self, width=16, height=8):
        self.width = width
        self.height = height

    def get_size(self):
        return self.width, self.height

    def get_at(self, position):
        x, y = position
        return (x % 256, y % 256, (x + y) % 256, 255)


class EnvironmentMapTests(unittest.TestCase):
    def test_face_directions_are_normalized(self):
        for face in ("+X", "-X", "+Y", "-Y", "+Z", "-Z"):
            direction = face_direction(face, 0.25, -0.5)
            self.assertAlmostEqual(sum(value * value for value in direction), 1.0)

    def test_invalid_face_is_rejected(self):
        with self.assertRaises(ValueError):
            face_direction("TOP", 0.0, 0.0)

    def test_direction_projection_is_finite_and_wrapped(self):
        u, v = direction_to_equirectangular_uv((1.0, 0.0, 0.0))
        self.assertGreaterEqual(u, 0.0)
        self.assertLess(u, 1.0)
        self.assertGreaterEqual(v, 0.0)
        self.assertLessEqual(v, 1.0)
        with self.assertRaises(ValueError):
            direction_to_equirectangular_uv((0.0, 0.0, 0.0))

    def test_panorama_converts_to_six_rgb_faces(self):
        faces = cubemap_faces_from_surface(FakeSurface(), 8)
        self.assertEqual(len(faces), 6)
        self.assertTrue(all(len(face) == 8 * 8 * 3 for face in faces))

    def test_invalid_panorama_aspect_ratio_is_rejected(self):
        with self.assertRaises(ValueError):
            cubemap_faces_from_surface(FakeSurface(8, 8), 8)

    def test_face_size_is_bounded(self):
        with self.assertRaises(ValueError):
            cubemap_faces_from_surface(FakeSurface(), 2)

    def test_procedural_environment_contains_six_complete_faces(self):
        faces = procedural_cubemap_faces(16)
        self.assertEqual(len(faces), 6)
        self.assertTrue(all(len(face) == 16 * 16 * 3 for face in faces))
        self.assertTrue(all(any(channel for channel in face) for face in faces))


if __name__ == "__main__":
    unittest.main()
