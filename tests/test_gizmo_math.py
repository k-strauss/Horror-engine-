"""Tests des calculs de manipulation des gizmos."""
import math
import unittest

from engine.editor.gizmo_math import GizmoMath


class GizmoMathTests(unittest.TestCase):
    def test_selects_nearest_projected_axis(self):
        endpoints = {"X": (100.0, 0.0), "Y": (0.0, -100.0), "Z": (60.0, 60.0)}
        self.assertEqual(GizmoMath.closest_axis((50, 3), (0, 0), endpoints)[0], "X")
        self.assertIsNone(GizmoMath.closest_axis((50, 30), (0, 0), endpoints, threshold=5))

    def test_axis_filter_is_respected(self):
        endpoints = {"X": (100.0, 0.0), "Y": (0.0, -100.0)}
        result = GizmoMath.closest_axis((0, -50), (0, 0), endpoints, allowed=("X",))
        self.assertEqual(result[0], "X")

    def test_projected_amount_has_signed_direction(self):
        self.assertAlmostEqual(GizmoMath.projected_amount((0, 0), (50, 0), (100, 0)), 0.625)
        self.assertAlmostEqual(GizmoMath.projected_amount((0, 0), (-50, 0), (100, 0)), -0.625)
        self.assertEqual(GizmoMath.projected_amount((0, 0), (10, 10), (0, 0)), 0.0)

    def test_rotation_delta_is_signed_and_wrap_safe(self):
        self.assertAlmostEqual(GizmoMath.rotation_delta((0, 0), (10, 0), (0, -10)), math.pi / 2)
        self.assertAlmostEqual(GizmoMath.rotation_delta((0, 0), (10, 0), (0, 10)), -math.pi / 2)
        self.assertEqual(GizmoMath.rotation_delta((0, 0), (0, 0), (1, 1)), 0.0)

    def test_snapping(self):
        self.assertAlmostEqual(GizmoMath.snapped(0.62, 0.25, True), 0.5)
        self.assertEqual(GizmoMath.snapped(0.62, 0.25, False), 0.62)
        with self.assertRaises(ValueError):
            GizmoMath.snapped(1, 0, True)

    def test_scale_factor_is_positive_and_multiplicative(self):
        self.assertGreater(GizmoMath.scale_factor(10), 1.0)
        self.assertLess(GizmoMath.scale_factor(-10), 1.0)
        self.assertGreaterEqual(GizmoMath.scale_factor(-10000), 0.01)
        self.assertLessEqual(GizmoMath.scale_factor(10000), 100.0)


if __name__ == "__main__":
    unittest.main()
