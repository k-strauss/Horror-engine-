"""Tests du directeur de tension et des lumières horrifiques."""
import unittest
from types import SimpleNamespace

from engine.core.system import EngineSystem
from engine.gameplay.ai_components import MonsterAIComponent
from engine.gameplay.components import PlayerControllerComponent
from engine.gameplay.horror import HorrorDirectorSystem, HorrorLightFlickerComponent
from engine.math import Transform, Vector3
from engine.scene import GameObject, PointLightComponent, Scene, SceneSystem


class HorrorDirectorTests(unittest.TestCase):
    def setUp(self):
        self.scene = Scene("Couloir")
        self.scenes = SceneSystem(self.scene)
        self.player = GameObject("Joueur", Transform(position=Vector3(0, 0, -2)))
        self.player.add_component(PlayerControllerComponent())
        self.scene.add_object(self.player)
        self.monster = GameObject("Monstre", Transform(position=Vector3(0, 0, 0)))
        self.ai = self.monster.add_component(MonsterAIComponent())
        self.scene.add_object(self.monster)
        self.lamp = GameObject("Lampe")
        self.light = self.lamp.add_component(PointLightComponent(intensity=20.0))
        self.flicker = self.lamp.add_component(HorrorLightFlickerComponent(strength=0.4, frequency=8, seed=7))
        self.scene.add_object(self.lamp)
        self.director = HorrorDirectorSystem(self.scenes)

    def test_director_is_engine_system(self):
        self.assertIsInstance(self.director, EngineSystem)

    def test_tension_tracks_monster_state_and_releases_smoothly(self):
        self.ai.state = "patrol"
        self.director.update(0.1)
        calm = self.director.tension
        self.ai.state = "chase"
        self.director.update(0.1)
        self.assertGreater(self.director.tension, calm)
        threat = self.director.tension
        self.ai.state = "patrol"
        self.director.update(0.1)
        self.assertLess(self.director.tension, threat)
        self.assertGreaterEqual(self.director.tension, 0.0)
        self.assertLessEqual(self.director.tension, 1.0)

    def test_flicker_is_bounded_and_shutdown_restores_light(self):
        base = self.light.intensity
        self.ai.state = "attack"
        for _ in range(10):
            self.director.update(0.05)
            self.assertGreaterEqual(self.light.intensity, 0.0)
            self.assertLessEqual(self.light.intensity, base)
        self.director.shutdown()
        self.assertEqual(self.light.intensity, base)

    def test_tension_drives_renderer_fog_and_restores_settings(self):
        renderer = SimpleNamespace(
            fog_start=8.0, fog_end=45.0, fog_color=(0.035, 0.045, 0.065)
        )
        director = HorrorDirectorSystem(self.scenes, renderer=renderer)
        self.ai.state = "attack"
        for _ in range(20):
            director.update(0.05)
        self.assertLess(renderer.fog_start, 8.0)
        self.assertLess(renderer.fog_end, 45.0)
        director.shutdown()
        self.assertEqual(renderer.fog_start, 8.0)
        self.assertEqual(renderer.fog_end, 45.0)
        self.assertEqual(renderer.fog_color, (0.035, 0.045, 0.065))

    def test_tension_adapts_audio_mix_and_restores_base_volumes(self):
        audio = SimpleNamespace(music_volume=0.8, bus_volumes={"AMBIANCE": 0.6})
        audio.set_music_volume = lambda value: setattr(audio, "music_volume", value)
        audio.set_bus_volume = lambda bus, value: audio.bus_volumes.__setitem__(bus, value)
        director = HorrorDirectorSystem(self.scenes, audio_system=audio)
        self.ai.state = "attack"
        for _ in range(20):
            director.update(0.05)
        self.assertLess(audio.music_volume, 0.8)
        self.assertGreater(audio.bus_volumes["AMBIANCE"], 0.6)
        director.shutdown()
        self.assertEqual(audio.music_volume, 0.8)
        self.assertEqual(audio.bus_volumes["AMBIANCE"], 0.6)

    def test_invalid_flicker_parameters_are_rejected(self):
        with self.assertRaises(ValueError):
            HorrorLightFlickerComponent(strength=1.1)
        with self.assertRaises(ValueError):
            HorrorLightFlickerComponent(frequency=0)
        with self.assertRaises(ValueError):
            HorrorLightFlickerComponent(seed=-1)

    def test_no_player_means_no_tension(self):
        self.scene.remove_object(self.player)
        self.ai.state = "attack"
        self.director.update(0.1)
        self.assertEqual(self.director.tension, 0.0)


if __name__ == "__main__":
    unittest.main()
