"""Tests unitaires du système physique 3D."""
import unittest

from engine.math import Quaternion, Transform, Vector3
from engine.physics import BoxColliderComponent, PhysicsSystem, RigidBodyComponent
from engine.scene import GameObject, Scene, SceneSystem


class PhysicsTests(unittest.TestCase):
    def setUp(self):
        self.scene = Scene("Physique")
        self.scenes = SceneSystem(self.scene)
        self.physics = PhysicsSystem(self.scenes)

    def add_box(self, name, position=Vector3.ZERO, *, dynamic=False, size=Vector3.ONE, trigger=False):
        obj = GameObject(name, Transform(position=position))
        obj.add_component(BoxColliderComponent(size, is_trigger=trigger))
        if dynamic:
            obj.add_component(RigidBodyComponent(use_gravity=False, linear_damping=0.0))
        self.scene.add_object(obj)
        return obj

    def test_components_validate_values(self):
        with self.assertRaises(ValueError):
            RigidBodyComponent(mass=0)
        with self.assertRaises(ValueError):
            RigidBodyComponent(restitution=1.5)
        with self.assertRaises(ValueError):
            BoxColliderComponent(Vector3(1, 0, 1))

    def test_gravity_accelerates_dynamic_body(self):
        obj = self.add_box("Chute", dynamic=True)
        body = obj.get_component(RigidBodyComponent)
        body.use_gravity = True
        self.physics.step(0.1)
        self.assertLess(obj.transform.position.y, 0.0)
        self.assertLess(body.velocity.y, 0.0)

    def test_static_body_does_not_move(self):
        obj = self.add_box("Statique")
        self.physics.step(0.1)
        self.assertEqual(obj.transform.position, Vector3.ZERO)

    def test_collision_resolves_overlap(self):
        wall = self.add_box("Mur")
        crate = self.add_box("Caisse", Vector3(0.8, 0, 0), dynamic=True)
        self.physics.step(1 / 60)
        self.assertGreater(crate.transform.position.x, 0.8)
        self.assertEqual(self.physics.last_step_contacts, 1)
        self.assertTrue(self.physics.active_contacts)

    def test_rotated_box_uses_correct_world_aabb(self):
        rotated = GameObject(
            "Poutre",
            Transform(rotation=Quaternion.from_axis_angle(Vector3(0, 0, 1), 1.5707963267948966)),
        )
        rotated.add_component(BoxColliderComponent(Vector3(4.0, 1.0, 1.0)))
        self.scene.add_object(rotated)
        obstacle = self.add_box("Obstacle", Vector3(0.0, 1.4, 0.0), dynamic=True, size=Vector3(0.5, 0.5, 0.5))
        self.physics.step()
        self.assertIn(tuple(sorted((rotated.id, obstacle.id))), self.physics.active_contacts)

    def test_static_trigger_pair_reports_overlap(self):
        first = self.add_box("Trigger-A", trigger=True)
        second = self.add_box("Trigger-B", trigger=True)
        self.physics.step()
        self.assertIn(tuple(sorted((first.id, second.id))), self.physics.active_contacts)

    def test_sweep_and_prune_reduces_narrowphase_candidates(self):
        wall = self.add_box("Mur", Vector3(0.5, 0, 0))
        crate = self.add_box("Caisse", Vector3.ZERO, dynamic=True)
        for index in range(20):
            self.add_box(f"Décor-{index}", Vector3(20 + index * 3, 0, 0))
        self.physics.step()
        self.assertEqual(self.physics.last_step_contacts, 1)
        self.assertEqual(self.physics.last_broadphase_candidates, 1)
        self.assertEqual(self.physics.last_narrowphase_tests, 1)
        self.assertIn(tuple(sorted((wall.id, crate.id))), self.physics.active_contacts)

    def test_trigger_reports_contact_without_push(self):
        trigger = self.add_box("Déclencheur", trigger=True)
        body = self.add_box("Joueur", Vector3(0.5, 0, 0), dynamic=True)
        before = body.transform.position
        self.physics.step()
        self.assertEqual(body.transform.position, before)
        self.assertEqual(self.physics.last_step_contacts, 1)

    def test_raycast_returns_nearest_hit(self):
        near = self.add_box("Proche", Vector3(0, 0, -3))
        self.add_box("Loin", Vector3(0, 0, -7))
        hit = self.physics.raycast(Vector3.ZERO, Vector3(0, 0, -1), 20)
        self.assertIsNotNone(hit)
        self.assertIs(hit.game_object, near)
        self.assertAlmostEqual(hit.distance, 2.5)
        self.assertAlmostEqual(hit.point.z, -2.5)

    def test_raycast_can_ignore_the_player_collider(self):
        player = self.add_box("Joueur", Vector3.ZERO)
        wall = self.add_box("Mur", Vector3(0, 0, -3))
        hit = self.physics.raycast(
            Vector3.ZERO, Vector3(0, 0, -1), 10, ignore_object=player
        )
        self.assertIsNotNone(hit)
        self.assertIs(hit.game_object, wall)

    def test_raycast_can_include_triggers(self):
        self.add_box("Trigger", Vector3(0, 0, -2), trigger=True)
        self.assertIsNone(self.physics.raycast(Vector3.ZERO, Vector3(0, 0, -1), 10))
        self.assertIsNotNone(self.physics.raycast(
            Vector3.ZERO, Vector3(0, 0, -1), 10, include_triggers=True
        ))

    def test_invalid_raycast_and_delta_time(self):
        with self.assertRaises(ValueError):
            self.physics.raycast(Vector3.ZERO, Vector3.ZERO)
        with self.assertRaises(ValueError):
            self.physics.update(-1)

    def test_fixed_timestep_caps_substeps_and_records_dropped_time(self):
        self.physics.update(1.0)
        self.assertLessEqual(self.physics.dropped_time, 0.25)
        self.assertGreater(self.physics.dropped_time, 0.0)

    def test_disabled_system_does_not_step(self):
        obj = self.add_box("Caisse", dynamic=True)
        self.physics.set_enabled(False)
        self.physics.update(0.2)
        self.assertEqual(obj.transform.position, Vector3.ZERO)


    def test_collider_offset_uses_world_transform(self):
        obj = self.add_box("Décalé")
        obj.transform.position = Vector3(3, 0, 0)
        obj.get_component(BoxColliderComponent).offset = Vector3(1, 0, 0)
        bodies = self.physics._bodies()
        self.assertEqual(bodies[0].center, Vector3(4, 0, 0))


if __name__ == "__main__":
    unittest.main()
