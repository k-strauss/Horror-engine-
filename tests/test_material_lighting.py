"""Tests des matériaux PBR et des composants lumineux."""
import unittest

from engine.material import Material
from engine.math import Vector3
from engine.scene import DirectionalLightComponent, PointLightComponent


class MaterialTests(unittest.TestCase):
    def test_default_material_is_valid(self):
        material = Material()
        self.assertEqual(material.base_color, (0.72, 0.76, 0.82))
        self.assertEqual(material.metallic, 0.0)
        self.assertEqual(material.roughness, 0.72)
        self.assertIsNone(material.texture_path)

    def test_material_parameters_are_validated(self):
        with self.assertRaises(ValueError):
            Material(metallic=1.1)
        with self.assertRaises(ValueError):
            Material(roughness=0.0)
        with self.assertRaises(ValueError):
            Material(base_color=(1.0, float("nan"), 0.0))
        with self.assertRaises(ValueError):
            Material(texture_path=" ")


class LightComponentTests(unittest.TestCase):
    def test_point_light_values(self):
        light = PointLightComponent((0.2, 0.4, 1.0), 25.0, 12.0)
        self.assertEqual(light.color, (0.2, 0.4, 1.0))
        self.assertEqual(light.intensity, 25.0)
        self.assertEqual(light.range, 12.0)

    def test_directional_light_normalizes_direction(self):
        light = DirectionalLightComponent(Vector3(0, -4, 0))
        self.assertEqual(light.direction, Vector3(0, -1, 0))

    def test_invalid_light_parameters_are_rejected(self):
        with self.assertRaises(ValueError):
            PointLightComponent(intensity=-1)
        with self.assertRaises(ValueError):
            PointLightComponent(range=0)
        with self.assertRaises(ValueError):
            DirectionalLightComponent(Vector3.ZERO)


if __name__ == "__main__":
    unittest.main()
