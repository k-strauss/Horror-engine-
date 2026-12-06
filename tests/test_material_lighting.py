"""Tests des matériaux PBR et des composants lumineux."""
import unittest

from engine.material import Material
from engine.renderer.material import Material as RendererMaterial
from engine.math import Vector3
from engine.geometry import create_cube
from engine.renderer import MeshRenderer
from engine.scene import GameObject, Scene, SceneSystem
from engine.editor.viewport import ViewportSystem
from engine.scene import DirectionalLightComponent, PointLightComponent


class MaterialTests(unittest.TestCase):
    def test_default_material_is_valid(self):
        material = Material()
        self.assertEqual(material.base_color, (0.72, 0.76, 0.82))
        self.assertEqual(material.metallic, 0.0)
        self.assertEqual(material.roughness, 0.72)
        self.assertIsNone(material.texture_path)
        self.assertIs(RendererMaterial, Material)

    def test_material_parameters_are_validated(self):
        with self.assertRaises(ValueError):
            Material(metallic=1.1)
        with self.assertRaises(ValueError):
            Material(roughness=0.0)
        with self.assertRaises(ValueError):
            Material(base_color=(1.0, float("nan"), 0.0))
        with self.assertRaises(ValueError):
            Material(texture_path=" ")
        with self.assertRaises(ValueError):
            Material(uv_tiling=(1.0, float("inf")))


class LightComponentTests(unittest.TestCase):
    def test_renderer_environment_defaults_are_configured(self):
        renderer = MeshRenderer()
        self.assertTrue(renderer.environment_enabled)
        self.assertEqual(renderer.environment_intensity, 0.35)
        self.assertEqual(renderer.environment_resolution, 64)
        self.assertEqual(renderer.environment_texture, 0)
        self.assertIsNone(renderer.environment_path)
        self.assertTrue(renderer.skybox_enabled)
        self.assertTrue(renderer.fog_enabled)
        self.assertEqual(renderer.fog_start, 8.0)
        self.assertEqual(renderer.fog_end, 45.0)
        self.assertTrue(renderer.skybox_enabled)
        self.assertTrue(renderer.fog_enabled)
        self.assertEqual(renderer.fog_start, 8.0)
        self.assertEqual(renderer.fog_end, 45.0)

    def test_vertex_buffer_contains_position_normal_and_uv(self):
        mesh = create_cube()
        packed = MeshRenderer._vertex_data(mesh)
        self.assertEqual(len(packed), mesh.vertex_count * 8)
        self.assertAlmostEqual(packed[6], mesh.uvs[0][0])
        self.assertAlmostEqual(packed[7], mesh.uvs[0][1])

    def test_viewport_collects_scene_lights_and_limits_point_lights(self):
        scene = Scene("Test lumière")
        directional = GameObject("Directionnelle")
        directional.add_component(DirectionalLightComponent(Vector3(0, -1, 0), intensity=1.5))
        scene.add_object(directional)
        for index in range(10):
            point = GameObject(f"Point {index}")
            point.add_component(PointLightComponent(intensity=2.0, range=6.0))
            scene.add_object(point)
        viewport = ViewportSystem(SceneSystem(scene))
        sun, points = viewport._collect_lighting()
        self.assertEqual(sun[2], 1.5)
        self.assertEqual(len(points), 8)
        self.assertEqual(points[0][2:], (2.0, 6.0))

    def test_inactive_hierarchy_and_disabled_lights_are_ignored(self):
        scene = Scene("Lumières inactives")
        inactive_parent = GameObject("Parent inactif")
        inactive_parent.active = False
        hidden_light = GameObject("Lumière masquée")
        hidden_light.add_component(PointLightComponent())
        inactive_parent.add_child(hidden_light)
        scene.add_object(inactive_parent)
        disabled_light = GameObject("Lumière désactivée")
        component = disabled_light.add_component(PointLightComponent())
        component.enabled = False
        scene.add_object(disabled_light)
        viewport = ViewportSystem(SceneSystem(scene))
        directional, points = viewport._collect_lighting()
        self.assertIsNone(directional)
        self.assertEqual(points, ())

        collapsed = GameObject("Directionnelle aplatie")
        collapsed.transform.scale = Vector3.ZERO
        collapsed.add_component(DirectionalLightComponent())
        scene.add_object(collapsed)
        directional, points = viewport._collect_lighting()
        self.assertIsNone(directional)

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
        with self.assertRaises(ValueError):
            DirectionalLightComponent(Vector3(float("nan"), 0.0, 0.0))
        with self.assertRaises(ValueError):
            PointLightComponent(color=(True, 0.0, 0.0))
        with self.assertRaises(ValueError):
            PointLightComponent(color=("1.0", 0.0, 0.0))


if __name__ == "__main__":
    unittest.main()
