"""Tests du composant audio de scène."""
import unittest

from engine.scene import AudioSourceComponent, GameObject
from engine.math import Transform, Vector3


class AudioSourceComponentTests(unittest.TestCase):
    def test_default_values_and_attachment(self):
        component = AudioSourceComponent()
        obj = GameObject("Haut-parleur")
        obj.add_component(component)
        self.assertIs(component.game_object, obj)
        self.assertEqual(component.volume, 1.0)
        self.assertFalse(component.loop)
        self.assertTrue(component.spatial)
        self.assertEqual(component.bus, "SFX")
        self.assertEqual(component.max_distance, 20.0)

    def test_audio_parameters_are_validated(self):
        for kwargs in (
            {"volume": -0.1}, {"volume": 1.1}, {"volume": float("nan")},
            {"min_distance": 20, "max_distance": 2}, {"min_distance": 0},
            {"bus": "MUSIC"}, {"echo_amount": 0.9}, {"echo_delay_ms": 20},
            {"loop": "yes"}, {"spatial": 1}, {"sound_path": "bad" + chr(0)},
        ):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                AudioSourceComponent(**kwargs)

    def test_distance_update_is_atomic(self):
        component = AudioSourceComponent()
        component.set_distances(2, 30)
        self.assertEqual((component.min_distance, component.max_distance), (2.0, 30.0))
        with self.assertRaises(ValueError):
            component.set_distances(40, 10)
        self.assertEqual((component.min_distance, component.max_distance), (2.0, 30.0))


if __name__ == "__main__":
    unittest.main()
