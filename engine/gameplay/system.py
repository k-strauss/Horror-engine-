"""Mode de jeu : contrôleur FPS, caméra, saut et interactions."""
from __future__ import annotations

import math
import pygame
from engine.core.system import EngineSystem
from engine.math import Quaternion, Vector3
from engine.physics import BoxColliderComponent, PhysicsSystem, RigidBodyComponent
from engine.scene import SceneSystem
from .camera import FirstPersonCamera
from .components import InteractableComponent, PlayerControllerComponent
from .inventory import InventoryComponent, ItemPickupComponent, LockedDoorComponent


class PlayerControllerSystem(EngineSystem):
    name = "player_controller"
    priority = 175

    def __init__(self, scene_system: SceneSystem, physics_system: PhysicsSystem, viewport) -> None:
        self.scene_system = scene_system
        self.physics_system = physics_system
        self.viewport = viewport
        self.play_mode = False
        self.camera = FirstPersonCamera()
        self._editor_camera = None
        self.player = None
        self.controller = None
        self.inventory = None
        self.last_interaction = ""
        self.last_prompt = ""
        self.last_target = None
        self._mouse_captured = False
        self._jump_requested = False
        self.noise_reporter = None
        self._noise_timer = 0.0

    def _find_player(self):
        for obj in self.scene_system.active_scene.iter_objects():
            component = obj.get_component(PlayerControllerComponent)
            if obj.active and component is not None and component.enabled:
                return obj, component
        return None, None

    def set_play_mode(self, enabled: bool) -> bool:
        enabled = bool(enabled)
        if enabled == self.play_mode:
            return True
        if enabled:
            player, controller = self._find_player()
            if player is None:
                self.last_interaction = "Ajoute un contrôleur joueur à la scène avant de jouer."
                return False
            body = player.get_component(RigidBodyComponent)
            collider = player.get_component(BoxColliderComponent)
            if body is None or collider is None:
                self.last_interaction = "Le joueur doit avoir un corps rigide et un collider boîte."
                return False
            self.player, self.controller = player, controller
            self.inventory = player.get_component(InventoryComponent)
            self.camera = FirstPersonCamera(controller.field_of_view)
            self.camera.yaw = math_yaw_from_rotation(player.transform.rotation)
            self._editor_camera = self.viewport.camera
            self.viewport.camera = self.camera
            self.viewport.play_mode = True
            self.play_mode = True
            self.last_interaction = "Mode jeu actif — Échap pour revenir à l'éditeur."
            pygame.event.set_grab(True)
            pygame.mouse.set_visible(False)
            self._mouse_captured = True
            self._jump_requested = False
            self.viewport.state.clear_selection()
            pygame.mouse.get_rel()
            return True
        self.play_mode = False
        self.viewport.play_mode = False
        if self._editor_camera is not None:
            self.viewport.camera = self._editor_camera
        self._editor_camera = None
        self.player = self.controller = self.inventory = None
        self.last_prompt = ""
        self._jump_requested = False
        if self._mouse_captured:
            pygame.event.set_grab(False)
            pygame.mouse.set_visible(True)
            self._mouse_captured = False
        self.last_interaction = "Retour à l'éditeur."
        return True

    def handle_event(self, event) -> None:
        if not self.play_mode:
            return
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.set_play_mode(False)
            elif event.key == pygame.K_e:
                self.interact()
            elif event.key == pygame.K_SPACE:
                self._jump_requested = True
        elif event.type == pygame.MOUSEMOTION:
            if self.controller is not None:
                dx, dy = getattr(event, "rel", (0, 0))
                self.camera.rotate(dx, dy, self.controller.mouse_sensitivity)

    def _grounded(self) -> bool:
        if self.player is None:
            return False
        origin = self.player.world_position + Vector3(0.0, -0.82, 0.0)
        hit = self.physics_system.raycast(
            origin, Vector3(0.0, -1.0, 0.0), 0.18, ignore_object=self.player
        )
        return hit is not None and hit.normal.y > 0.35

    def interact(self) -> bool:
        if not self.play_mode or self.player is None or self.controller is None:
            return False
        hit = self.physics_system.raycast(
            self.camera.position, self.camera.forward, self.controller.interaction_distance,
            include_triggers=True, ignore_object=self.player,
        )
        if hit is None:
            self.last_interaction = "Rien à portée."
            return False
        target = hit.game_object
        pickup = target.get_component(ItemPickupComponent)
        if pickup is not None and pickup.enabled:
            if self.inventory is None:
                self.last_interaction = "Le joueur ne possède pas d'inventaire."
                return False
            added = self.inventory.add_item(pickup.item_id, pickup.quantity)
            if added <= 0:
                self.last_interaction = "Inventaire plein."
                return False
            pickup.quantity -= added
            self.last_interaction = f"Récupéré : {pickup.display_name} x{added}"
            if pickup.quantity <= 0:
                target.active = False
            return True
        component = target.get_component(InteractableComponent)
        if component is None or not component.enabled or hit.distance > component.max_distance:
            self.last_interaction = "Cet objet n'est pas interactif."
            return False
        locked = target.get_component(LockedDoorComponent)
        self.last_interaction = locked.interact(self.inventory, component) if locked is not None and locked.enabled else component.interact()
        return True

    def update(self, delta_time: float) -> None:
        if not self.play_mode or self.player is None or self.controller is None:
            return
        body = self.player.get_component(RigidBodyComponent)
        if body is None or not body.enabled:
            self.set_play_mode(False)
            return
        keys = pygame.key.get_pressed()
        forward = self.camera.forward
        flat_forward = Vector3(forward.x, 0.0, forward.z).normalized()
        right = self.camera.right
        direction = Vector3.ZERO
        direction = direction + flat_forward * (float(keys[pygame.K_w] or keys[pygame.K_z]) - float(keys[pygame.K_s]))
        direction = direction + right * (float(keys[pygame.K_d]) - float(keys[pygame.K_a] or keys[pygame.K_q]))
        if direction.length_squared() > 1.0:
            direction = direction.normalized()
        speed = self.controller.walk_speed * (
            self.controller.sprint_multiplier if keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT] else 1.0
        )
        grounded = self._grounded()
        vertical = body.velocity.y
        if grounded and vertical < 0.0:
            vertical = 0.0
        if self._jump_requested and grounded and self.controller.jump_speed > 0.0:
            vertical = self.controller.jump_speed
        self._jump_requested = False
        body.velocity = Vector3(direction.x * speed, vertical, direction.z * speed)
        self._noise_timer -= delta_time
        if self.noise_reporter is not None and direction.length_squared() > 0.01 and self._noise_timer <= 0.0:
            self.noise_reporter(self.player.world_position, 0.85 if speed > self.controller.walk_speed else 0.45)
            self._noise_timer = 0.35 if speed > self.controller.walk_speed else 0.65
        self.camera.position = self.player.world_position + Vector3(0.0, self.controller.eye_height, 0.0)
        hit = self.physics_system.raycast(
            self.camera.position, self.camera.forward, self.controller.interaction_distance,
            include_triggers=True, ignore_object=self.player,
        )
        target = hit.game_object if hit else None
        component = target.get_component(InteractableComponent) if target else None
        pickup = target.get_component(ItemPickupComponent) if target else None
        locked = target.get_component(LockedDoorComponent) if target else None
        if pickup is not None and pickup.enabled:
            self.last_target = target
            self.last_prompt = f"Ramasser {pickup.display_name} x{pickup.quantity}"
        elif component is not None and component.enabled and hit.distance <= component.max_distance:
            self.last_target = target
            self.last_prompt = component.prompt + (" (verrouillée)" if locked is not None and locked.enabled and locked.locked else "")
        else:
            self.last_target = None
            self.last_prompt = ""


    def shutdown(self) -> None:
        if self.play_mode:
            self.set_play_mode(False)


def math_yaw_from_rotation(rotation) -> float:
    forward = rotation.rotate_vector(Vector3.FORWARD)
    return math.atan2(forward.x, -forward.z)
