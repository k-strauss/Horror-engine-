"""Tests unitaires de la configuration du moteur."""

import unittest

from engine.core.config import EngineConfig


class EngineConfigTests(unittest.TestCase):
    def test_default_configuration_is_valid(self):
        EngineConfig().validate()

    def test_rejects_resolution_below_minimum(self):
        with self.assertRaises(ValueError):
            EngineConfig(width=640, height=480).validate()

    def test_rejects_non_positive_fps(self):
        with self.assertRaises(ValueError):
            EngineConfig(target_fps=0).validate()

    def test_rejects_invalid_color_component(self):
        with self.assertRaises(ValueError):
            EngineConfig(background_color=(0.0, 0.0, 1.5, 1.0)).validate()


if __name__ == "__main__":
    unittest.main()
