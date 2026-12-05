"""Tests de la caméra de l'éditeur, indépendants d'un contexte graphique."""

import math
import unittest

from engine.editor import EditorCamera
from engine.math import Matrix4, Vector3


class EditorCameraTests(unittest.TestCase):
    def test_default_camera_looks_toward_target(self):
        camera = EditorCamera()
        self.assertTrue(camera.forward.almost_equal((camera.target - camera.position).normalized()))
        transformed_eye = camera.view_matrix().transform_point(camera.position)
        self.assertTrue(transformed_eye.almost_equal(Vector3.ZERO))

    def test_projection_uses_viewport_aspect_ratio(self):
        camera = EditorCamera()
        wide = camera.projection_matrix(1600, 900)
        square = camera.projection_matrix(800, 800)
        self.assertNotEqual(wide.rows[0][0], square.rows[0][0])
        with self.assertRaises(ValueError):
            camera.projection_matrix(0, 720)

    def test_orbit_changes_angles_and_clamps_pitch(self):
        camera = EditorCamera()
        initial_position = camera.position
        camera.orbit(100, 50)
        self.assertNotEqual(camera.position, initial_position)
        camera.orbit(0, 100000)
        self.assertLessEqual(camera.pitch, math.radians(89.0))

    def test_zoom_is_clamped(self):
        camera = EditorCamera(distance=5, min_distance=2, max_distance=10)
        camera.zoom(1000)
        self.assertEqual(camera.distance, 2)
        camera.zoom(-1000)
        self.assertEqual(camera.distance, 10)

    def test_move_and_pan_change_target(self):
        camera = EditorCamera()
        original = camera.target
        camera.move(1, 1, 1, 1.0)
        self.assertNotEqual(camera.target, original)
        previous = camera.target
        camera.pan(1, 1)
        self.assertNotEqual(camera.target, previous)

    def test_invalid_camera_configuration_is_rejected(self):
        with self.assertRaises(ValueError):
            EditorCamera(distance=0)
        with self.assertRaises(ValueError):
            EditorCamera(near=10, far=1)
        with self.assertRaises(ValueError):
            EditorCamera(fov_degrees=180)


if __name__ == "__main__":
    unittest.main()
