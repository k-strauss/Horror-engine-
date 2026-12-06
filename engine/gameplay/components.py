"""Composants de gameplay : joueur à la première personne et objets interactifs."""
from __future__ import annotations

import math
from engine.math import Vector3
from engine.scene.component import Component


def _finite(value: float, label: str) -> float:
    if isinstance(value, bool):
        raise ValueError(f"{label} doit être un nombre fini.")
    result = float(value)
    if not math.isfinite(result):
        raise ValueError(f"{label} doit être un nombre fini.")
    return result


class PlayerControllerComponent(Component):
    """Réglages persistants du contrôleur FPS attaché au GameObject joueur."""

    def __init__(
        self,
        walk_speed: float = 4.5,
        sprint_multiplier: float = 1.65,
        jump_speed: float = 5.0,
        eye_height: float = 0.68,
        mouse_sensitivity: float = 0.0025,
        field_of_view: float = 75.0,
        interaction_distance: float = 2.8,
    ) -> None:
        super().__init__()
        self.walk_speed = 4.5
        self.sprint_multiplier = 1.65
        self.jump_speed = 5.0
        self.eye_height = 0.68
        self.mouse_sensitivity = 0.0025
        self.field_of_view = 75.0
        self.interaction_distance = 2.8
        self.set_movement(walk_speed, sprint_multiplier, jump_speed)
        self.set_view(eye_height, mouse_sensitivity, field_of_view)
        self.set_interaction_distance(interaction_distance)

    def set_movement(self, walk_speed: float, sprint_multiplier: float, jump_speed: float) -> None:
        walk = _finite(walk_speed, "La vitesse de marche")
        sprint = _finite(sprint_multiplier, "Le multiplicateur de sprint")
        jump = _finite(jump_speed, "La vitesse de saut")
        if not 0.1 <= walk <= 30.0:
            raise ValueError("La vitesse de marche doit être entre 0,1 et 30.")
        if not 1.0 <= sprint <= 4.0:
            raise ValueError("Le multiplicateur de sprint doit être entre 1 et 4.")
        if not 0.0 <= jump <= 20.0:
            raise ValueError("La vitesse de saut doit être entre 0 et 20.")
        self.walk_speed, self.sprint_multiplier, self.jump_speed = walk, sprint, jump

    def set_view(self, eye_height: float, mouse_sensitivity: float, field_of_view: float) -> None:
        eye = _finite(eye_height, "La hauteur des yeux")
        sensitivity = _finite(mouse_sensitivity, "La sensibilité souris")
        fov = _finite(field_of_view, "Le champ de vision")
        if not 0.2 <= eye <= 3.0:
            raise ValueError("La hauteur des yeux doit être entre 0,2 et 3.")
        if not 0.0001 <= sensitivity <= 0.02:
            raise ValueError("La sensibilité souris doit être entre 0,0001 et 0,02.")
        if not 40.0 <= fov <= 110.0:
            raise ValueError("Le champ de vision doit être entre 40 et 110 degrés.")
        self.eye_height, self.mouse_sensitivity, self.field_of_view = eye, sensitivity, fov

    def set_interaction_distance(self, value: float) -> None:
        distance = _finite(value, "La distance d'interaction")
        if not 0.5 <= distance <= 10.0:
            raise ValueError("La distance d'interaction doit être entre 0,5 et 10 mètres.")
        self.interaction_distance = distance


class InteractableComponent(Component):
    """Objet ciblable au centre de l'écran avec action simple et message d'aide."""

    ACTIONS = ("toggle_active", "toggle_door")

    def __init__(
        self,
        prompt: str = "Interagir",
        max_distance: float = 2.8,
        action: str = "toggle_door",
        open_angle_degrees: float = 90.0,
    ) -> None:
        super().__init__()
        self.prompt = str(prompt).strip() or "Interagir"
        self.max_distance = _finite(max_distance, "La distance d'interaction")
        self.open_angle_degrees = _finite(open_angle_degrees, "L'angle d'ouverture")
        if not 0.2 <= self.max_distance <= 20.0:
            raise ValueError("La distance d'interaction doit être entre 0,2 et 20 mètres.")
        if not 1.0 <= abs(self.open_angle_degrees) <= 180.0:
            raise ValueError("L'angle de porte doit être entre 1 et 180 degrés.")
        if action not in self.ACTIONS:
            raise ValueError(f"Action inconnue : {action!r}.")
        self.action = action
        self.is_open = False
        self._closed_rotation = None

    def on_attach(self, game_object) -> None:
        self._closed_rotation = game_object.transform.rotation
        if self.is_open and self.action == "toggle_door":
            from engine.math import Quaternion
            inverse_open = Quaternion.from_axis_angle(
                Vector3.UP, -math.radians(self.open_angle_degrees)
            )
            self._closed_rotation = (game_object.transform.rotation * inverse_open).normalized()

    def interact(self) -> str:
        if self.game_object is None:
            return ""
        if self.action == "toggle_active":
            self.game_object.active = not self.game_object.active
            return "Objet activé" if self.game_object.active else "Objet désactivé"
        from engine.math import Quaternion
        self.is_open = not self.is_open
        base = self._closed_rotation or self.game_object.transform.rotation
        angle = math.radians(self.open_angle_degrees) * (1.0 if self.is_open else 0.0)
        self.game_object.transform.rotation = (
            base * Quaternion.from_axis_angle(Vector3.UP, angle)
        ).normalized()
        return "Porte ouverte" if self.is_open else "Porte fermée"
