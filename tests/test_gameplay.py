"""Tests du contrôleur FPS, de la caméra et des objets interactifs."""
import unittest

from engine.gameplay import FirstPersonCamera, InteractableComponent, PlayerControllerComponent
from engine.gameplay.system import PlayerControllerSystem
from engine.math import Quaternion, Vector3
from engine.physics import PhysicsSystem
from engine.scene import GameObject, Scene, SceneSystem


class GameplayTests(unittest.TestCase):
    def test_player_controller_defaults_and_validation(self):
        player = PlayerControllerComponent()
        self.assertEqual(player.walk_speed, 4.5)
        self.assertEqual(player.interaction_distance, 2.8)
        with self.assertRaises(ValueError):
            player.set_movement(0, 1.5, 5)
        with self.assertRaises(ValueError):
            player.set_view(0.1, 0.002, 75)
        with self.assertRaises(ValueError):
            player.set_interaction_distance(50)

    def test_first_person_camera_forward_and_rotation(self):
        camera = FirstPersonCamera()
        self.assertTrue(camera.forward.almost_equal(Vector3.FORWARD))
        camera.rotate(100, 0, 0.005)
        self.assertNotAlmostEqual(camera.forward.x, 0.0)
        camera.rotate(0, 100000, 0.01)
        self.assertLessEqual(camera.pitch, 1.56)
        self.assertGreaterEqual(camera.pitch, -1.56)

    def test_interactable_door_opens_and_closes_from_base_rotation(self):
        obj = GameObject("Porte")
        base = Quaternion.from_axis_angle(Vector3.UP, 0.2)
        obj.transform.rotation = base
        component = obj.add_component(InteractableComponent("Ouvrir", action="toggle_door"))
        self.assertEqual(component.interact(), "Porte ouverte")
        self.assertTrue(component.is_open)
        self.assertNotEqual(obj.transform.rotation, base)
        self.assertEqual(component.interact(), "Porte fermée")
        self.assertFalse(component.is_open)
        self.assertTrue(obj.transform.rotation.almost_equal(base) if hasattr(obj.transform.rotation, "almost_equal") else abs(obj.transform.rotation.y-base.y) < 1e-6)

    def test_toggle_active_interactable(self):
        obj = GameObject("Lampe")
        component = obj.add_component(InteractableComponent("Allumer", action="toggle_active"))
        self.assertEqual(component.interact(), "Objet désactivé")
        self.assertFalse(obj.active)
        self.assertEqual(component.interact(), "Objet activé")
        self.assertTrue(obj.active)

    def test_invalid_interactable_action_is_rejected(self):
        with self.assertRaises(ValueError):
            InteractableComponent(action="explode")

    def test_player_system_reports_missing_player_without_entering_play_mode(self):
        scene_system = SceneSystem(Scene("Vide"))
        physics = PhysicsSystem(scene_system)
        class Viewport:
            camera = object()
            play_mode = False
        controller = PlayerControllerSystem(scene_system, physics, Viewport())
        self.assertFalse(controller.set_play_mode(True))
        self.assertFalse(controller.play_mode)
        self.assertIn("Ajoute un contrôleur joueur", controller.last_interaction)


if __name__ == "__main__":
    unittest.main()
