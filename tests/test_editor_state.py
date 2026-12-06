"""Tests de l'état de sélection et des outils de transformation."""
import unittest
from engine.editor.editor_state import EditorState
from engine.math import Transform, Vector3
from engine.scene import GameObject, Scene, SceneSystem

class EditorStateTests(unittest.TestCase):
    def setUp(self):
        scene = Scene("Test")
        self.obj = GameObject("Cube", Transform(position=Vector3.ZERO))
        scene.add_object(self.obj)
        self.system = SceneSystem(scene)
        self.state = EditorState(self.system)

    def test_select_only_object_from_active_scene(self):
        self.state.select(self.obj)
        self.assertIs(self.state.selected, self.obj)
        with self.assertRaises(ValueError):
            self.state.select(GameObject("Intrus"))

    def test_editor_state_supports_multiple_selection_and_primary_target(self):
        second = GameObject("Deuxième")
        self.system.active_scene.add_object(second)
        self.state.select(self.obj)
        self.state.select(second, additive=True)
        self.assertEqual(self.state.selected_objects, (self.obj, second))
        self.assertIs(self.state.selected, second)
        self.state.select(self.obj, additive=True, toggle=True)
        self.assertEqual(self.state.selected_objects, (second,))

    def test_clearing_selection_removes_all_selected_objects(self):
        second = GameObject("Deuxième")
        self.system.active_scene.add_object(second)
        self.state.selection.select_many((self.obj, second))
        self.state.clear_selection()
        self.assertEqual(self.state.selected_objects, ())
        self.assertIsNone(self.state.selected)

    def test_modes_and_axes_are_validated(self):
        self.state.set_mode("Échelle")
        self.state.set_axis("Y")
        self.assertEqual(self.state.mode, "Échelle")
        self.assertEqual(self.state.axis, "Y")
        with self.assertRaises(ValueError):
            self.state.set_mode("Voler")
        with self.assertRaises(ValueError):
            self.state.set_axis("Q")

    def test_coordinate_space_and_snapping_settings(self):
        self.state.set_coordinate_space("Local")
        self.assertEqual(self.state.coordinate_space, "Local")
        self.state.set_coordinate_space("Monde")
        self.assertEqual(self.state.coordinate_space, "Monde")
        with self.assertRaises(ValueError):
            self.state.set_coordinate_space("Camera")
        self.state.set_snap_enabled(True)
        self.assertTrue(self.state.snap_enabled)
        self.state.set_snap_enabled(False)
        self.assertFalse(self.state.snap_enabled)

    def test_dynamic_shadow_setting_can_be_toggled(self):
        self.assertTrue(self.state.shadows_enabled)
        self.state.set_shadows_enabled(False)
        self.assertFalse(self.state.shadows_enabled)
        self.state.set_shadows_enabled(True)
        self.assertTrue(self.state.shadows_enabled)

    def test_point_shadow_setting_can_be_toggled(self):
        self.assertTrue(self.state.point_shadows_enabled)
        self.state.set_point_shadows_enabled(False)
        self.assertFalse(self.state.point_shadows_enabled)
        self.state.set_point_shadows_enabled(True)
        self.assertTrue(self.state.point_shadows_enabled)

    def test_environment_settings_validate_and_request_reload(self):
        self.assertTrue(self.state.environment_enabled)
        self.state.set_environment_enabled(False)
        self.assertFalse(self.state.environment_enabled)
        self.state.set_environment_intensity(1.75)
        self.assertEqual(self.state.environment_intensity, 1.75)
        with self.assertRaises(ValueError):
            self.state.set_environment_intensity(6.0)
        self.state.environment_path = "assets/warehouse.png"
        self.state.request_environment_reload()
        self.assertTrue(self.state.environment_reload_requested)

    def test_atmosphere_settings_are_validated(self):
        self.assertTrue(self.state.skybox_enabled)
        self.state.set_skybox_enabled(False)
        self.assertFalse(self.state.skybox_enabled)
        self.assertTrue(self.state.fog_enabled)
        self.state.set_fog_enabled(False)
        self.assertFalse(self.state.fog_enabled)
        self.state.set_fog_color((0.1, 0.2, 0.3))
        self.assertEqual(self.state.fog_color, (0.1, 0.2, 0.3))
        with self.assertRaises(ValueError):
            self.state.set_fog_color((1.1, 0.0, 0.0))
        self.state.set_fog_range(12.0, 80.0)
        self.assertEqual((self.state.fog_start, self.state.fog_end), (12.0, 80.0))
        with self.assertRaises(ValueError):
            self.state.set_fog_range(80.0, 12.0)

    def test_particle_and_postprocess_settings_are_validated(self):
        self.assertTrue(self.state.particles_enabled)
        self.state.set_particles_enabled(False)
        self.assertFalse(self.state.particles_enabled)
        self.state.set_particle_style("Fumée")
        self.assertEqual(self.state.particle_style, "Fumée")
        with self.assertRaises(ValueError):
            self.state.set_particle_style("Pluie")
        self.state.set_particle_count(500)
        self.assertEqual(self.state.particle_count, 500)
        with self.assertRaises(ValueError):
            self.state.set_particle_count(1001)
        self.assertTrue(self.state.postprocess_enabled)
        self.state.set_postprocess_enabled(False)
        self.assertFalse(self.state.postprocess_enabled)
        self.state.set_vignette_intensity(0.7)
        self.assertEqual(self.state.vignette_intensity, 0.7)
        with self.assertRaises(ValueError):
            self.state.set_vignette_intensity(1.1)
        self.state.set_film_grain_intensity(0.1)
        self.assertEqual(self.state.film_grain_intensity, 0.1)
        with self.assertRaises(ValueError):
            self.state.set_film_grain_intensity(0.3)

    def test_hdr_bloom_and_volumetric_settings_are_validated(self):
        self.assertTrue(self.state.bloom_enabled)
        self.state.set_bloom_enabled(False)
        self.assertFalse(self.state.bloom_enabled)
        self.state.set_bloom_intensity(2.4)
        self.assertEqual(self.state.bloom_intensity, 2.4)
        with self.assertRaises(ValueError):
            self.state.set_bloom_intensity(5.1)
        self.assertTrue(self.state.volumetric_fog_enabled)
        self.state.set_volumetric_fog_enabled(False)
        self.assertFalse(self.state.volumetric_fog_enabled)
        self.state.set_volumetric_fog_density(0.12)
        self.assertEqual(self.state.volumetric_fog_density, 0.12)
        with self.assertRaises(ValueError):
            self.state.set_volumetric_fog_density(2.1)

    def test_move_nudge_changes_only_selected_axis(self):
        self.state.select(self.obj)
        self.state.set_axis("X")
        self.assertTrue(self.state.nudge(1, 0.5))
        self.assertEqual(self.obj.transform.position, Vector3(0.5, 0, 0))

    def test_scale_never_reaches_zero(self):
        self.state.select(self.obj)
        self.state.set_mode("Échelle")
        self.state.set_axis("XYZ")
        self.state.nudge(-1, 100)
        self.assertEqual(self.obj.transform.scale, Vector3(0.01, 0.01, 0.01))

    def test_rotation_mode_changes_quaternion(self):
        self.state.select(self.obj)
        self.state.set_mode("Tourner")
        before = self.obj.transform.rotation
        self.assertTrue(self.state.nudge(1, 0.25))
        self.assertNotEqual(self.obj.transform.rotation, before)

    def test_removed_selection_is_cleared(self):
        self.state.select(self.obj)
        self.system.active_scene.remove_object(self.obj)
        self.state.validate_selection()
        self.assertIsNone(self.state.selected)

if __name__ == "__main__":
    unittest.main()
