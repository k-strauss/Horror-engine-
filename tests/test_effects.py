"""Tests du système de particules d'ambiance."""
import unittest

from engine.renderer.effects import ParticleSystem


class ParticleSystemTests(unittest.TestCase):
    def test_default_particles_are_created_and_have_eight_attributes(self):
        system = ParticleSystem(count=12, seed=4)
        self.assertEqual(len(system.particles), 12)
        self.assertEqual(len(system.vertex_data()), 12 * 8)

    def test_same_seed_produces_same_initial_particles(self):
        first = ParticleSystem(count=8, seed=42)
        second = ParticleSystem(count=8, seed=42)
        self.assertEqual(first.vertex_data(), second.vertex_data())

    def test_supported_styles_change_particle_appearance(self):
        system = ParticleSystem(count=4, seed=2)
        dust = system.vertex_data()
        system.set_style("Fumée")
        smoke = system.vertex_data()
        self.assertNotEqual(dust, smoke)
        system.set_style("Braises")
        self.assertEqual(len(system.vertex_data()), 32)

    def test_count_can_be_changed_within_limits(self):
        system = ParticleSystem(count=3)
        system.set_count(10)
        self.assertEqual(len(system.particles), 10)
        system.set_count(1)
        self.assertEqual(len(system.particles), 1)
        system.set_count(0)
        self.assertEqual(system.vertex_data(), ())

    def test_invalid_count_and_style_are_rejected(self):
        for count in (-1, 1001, 1.5, True):
            with self.subTest(count=count), self.assertRaises(ValueError):
                ParticleSystem(count=count)
        with self.assertRaises(ValueError):
            ParticleSystem(style="Pluie")
        with self.assertRaises(ValueError):
            ParticleSystem().set_style("Étincelles")

    def test_update_moves_particles_and_tracks_camera_translation(self):
        system = ParticleSystem(count=5, seed=9)
        before = system.particles[0].position
        system.update(0.1, (10.0, 0.0, 0.0))
        after = system.particles[0].position
        self.assertGreater(after[0], before[0] + 9.0)
        self.assertEqual(len(system.vertex_data()), 40)

    def test_update_rejects_invalid_time_and_camera(self):
        system = ParticleSystem()
        with self.assertRaises(ValueError):
            system.update(-0.1, (0.0, 0.0, 0.0))
        with self.assertRaises(ValueError):
            system.update(0.1, (0.0, float("nan"), 0.0))
        with self.assertRaises(ValueError):
            system.update(0.1, (0.0, 0.0))

    def test_large_delta_is_capped_for_stability(self):
        system = ParticleSystem(count=2, seed=3)
        system.update(5.0, (0.0, 0.0, 0.0))
        self.assertLessEqual(system.particles[0].age, 0.1)


if __name__ == "__main__":
    unittest.main()
