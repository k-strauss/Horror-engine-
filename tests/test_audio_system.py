"""Tests sans périphérique audio pour le système de lecture."""
import unittest
from unittest.mock import patch
import pygame

from engine.audio.system import AudioSystem
from engine.math import Vector3
from engine.scene import AudioSourceComponent, GameObject, Scene, SceneSystem


class AudioSystemTests(unittest.TestCase):
    def setUp(self):
        self.scene_system = SceneSystem(Scene("Audio"))
        self.system = AudioSystem(self.scene_system)

    def test_volume_and_bus_values_are_validated(self):
        with self.assertRaises(ValueError):
            AudioSystem(self.scene_system, master_volume=1.5)
        with self.assertRaises(ValueError):
            self.system.set_bus_volume("MUSIC", 0.5)
        with self.assertRaises(ValueError):
            self.system.set_master_volume(-0.1)
        self.system.set_bus_volume("AMBIANCE", 0.4)
        self.assertEqual(self.system.bus_volumes["AMBIANCE"], 0.4)

    def test_spatial_attenuation_and_pan_are_bounded(self):
        obj = GameObject("Source", )
        component = obj.add_component(AudioSourceComponent(volume=0.8, min_distance=1, max_distance=10))
        self.scene_system.active_scene.add_object(obj)
        left, right = self.system._spatial_volume(component, Vector3.ZERO, Vector3.RIGHT)
        self.assertAlmostEqual(left, 0.8)
        self.assertAlmostEqual(right, 0.8)
        obj.transform.position = Vector3(5, 0, 0)
        left, right = self.system._spatial_volume(component, Vector3.ZERO, Vector3.RIGHT)
        self.assertEqual(left, 0.0)
        self.assertGreater(right, 0.0)
        obj.transform.position = Vector3(20, 0, 0)
        self.assertEqual(self.system._spatial_volume(component, Vector3.ZERO, Vector3.RIGHT), (0.0, 0.0))

    def test_non_spatial_source_uses_equal_stereo_volume(self):
        obj = GameObject("Ambiance")
        component = obj.add_component(AudioSourceComponent(volume=0.6, spatial=False, bus="AMBIANCE"))
        self.scene_system.active_scene.add_object(obj)
        self.system.set_bus_volume("AMBIANCE", 0.5)
        self.assertEqual(self.system._spatial_volume(component, Vector3.ZERO, Vector3.RIGHT), (0.3, 0.3))

    def test_initialization_degrades_gracefully_without_audio_device(self):
        with patch("pygame.mixer.get_init", return_value=None), patch(
            "pygame.mixer.init", side_effect=pygame.error("device unavailable")
        ):
            self.system.initialize(object())
        self.assertFalse(self.system.available)
        self.system.shutdown()

    def test_one_shot_component_does_not_restart_until_its_settings_change(self):
        obj = GameObject("Son")
        component = obj.add_component(AudioSourceComponent("one.wav"))
        self.scene_system.active_scene.add_object(obj)
        channel = unittest.mock.Mock()
        channel.get_busy.return_value = False
        with patch.object(self.system, "_load_sound", return_value=object()), patch(
            "pygame.mixer.find_channel", return_value=channel
        ):
            self.system.available = True
            self.system.update(0.016)
            self.system.update(0.016)
            self.assertEqual(channel.play.call_count, 1)
            component.sound_path = "two.wav"
            self.system.update(0.016)
            self.assertEqual(channel.play.call_count, 2)
        self.system.shutdown()

    def test_listener_provider_uses_camera_basis(self):
        class Listener:
            position = Vector3(1, 2, 3)
            right = Vector3.RIGHT
        system = AudioSystem(self.scene_system, listener_provider=lambda: Listener())
        position, right = system._listener()
        self.assertEqual(position, Listener.position)
        self.assertEqual(right, Vector3.RIGHT)


if __name__ == "__main__":
    unittest.main()
