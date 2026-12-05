"""Caméra orbitale de l'éditeur 3D."""

from __future__ import annotations

import math
from engine.math import Matrix4, Vector3


class EditorCamera:
    """Caméra orbitale avec zoom, rotation à la souris et déplacement clavier.

    Contrôles :
    - bouton central maintenu + mouvement souris : orbite ;
    - molette : zoom ;
    - W/A/S/D : déplacement horizontal de la cible ;
    - Q/E : déplacement vertical de la cible.
    """

    def __init__(
        self,
        target: Vector3 | None = None,
        distance: float = 8.0,
        yaw: float = 0.0,
        pitch: float = 0.25,
        fov_degrees: float = 60.0,
        near: float = 0.1,
        far: float = 1000.0,
        min_distance: float = 1.0,
        max_distance: float = 250.0,
        orbit_sensitivity: float = 0.008,
        zoom_sensitivity: float = 0.85,
        move_speed: float = 5.0,
    ) -> None:
        self.target = target or Vector3.ZERO
        self.min_distance = self._positive(min_distance, "distance minimale")
        self.max_distance = self._positive(max_distance, "distance maximale")
        if self.max_distance <= self.min_distance:
            raise ValueError("La distance maximale doit dépasser la distance minimale.")
        self.distance = self._positive(distance, "distance")
        self.distance = min(self.max_distance, max(self.min_distance, self.distance))
        self.yaw = float(yaw)
        self.pitch = float(pitch)
        self.fov_degrees = float(fov_degrees)
        self.near = self._positive(near, "plan proche")
        self.far = self._positive(far, "plan éloigné")
        self.orbit_sensitivity = self._positive(orbit_sensitivity, "sensibilité orbitale")
        self.zoom_sensitivity = self._positive(zoom_sensitivity, "sensibilité du zoom")
        self.move_speed = self._positive(move_speed, "vitesse de déplacement")
        if not 1.0 < self.fov_degrees < 179.0:
            raise ValueError("Le champ de vision doit être compris entre 1 et 179 degrés.")
        if self.far <= self.near:
            raise ValueError("Le plan éloigné doit être plus loin que le plan proche.")
        self.pitch = self._clamp_pitch(self.pitch)

    @staticmethod
    def _positive(value: float, label: str) -> float:
        if not isinstance(value, (int, float)) or isinstance(value, bool) or not math.isfinite(value) or value <= 0:
            raise ValueError(f"{label} doit être un nombre fini strictement positif.")
        return float(value)

    @staticmethod
    def _clamp_pitch(value: float) -> float:
        limit = math.radians(89.0)
        return min(limit, max(-limit, value))

    @property
    def position(self) -> Vector3:
        horizontal = math.cos(self.pitch) * self.distance
        return self.target + Vector3(
            math.sin(self.yaw) * horizontal,
            math.sin(self.pitch) * self.distance,
            math.cos(self.yaw) * horizontal,
        )

    @property
    def forward(self) -> Vector3:
        return (self.target - self.position).normalized()

    @property
    def right(self) -> Vector3:
        return self.forward.cross(Vector3.UP).normalized()

    def view_matrix(self) -> Matrix4:
        return Matrix4.look_at(self.position, self.target, Vector3.UP)

    def projection_matrix(self, width: int, height: int) -> Matrix4:
        if not isinstance(width, int) or not isinstance(height, int) or width <= 0 or height <= 0:
            raise ValueError("La taille du viewport doit être composée d'entiers positifs.")
        return Matrix4.perspective(
            math.radians(self.fov_degrees), width / height, self.near, self.far
        )

    def orbit(self, delta_x: float, delta_y: float) -> None:
        self.yaw -= float(delta_x) * self.orbit_sensitivity
        self.pitch = self._clamp_pitch(self.pitch - float(delta_y) * self.orbit_sensitivity)

    def zoom(self, wheel_steps: float) -> None:
        factor = self.zoom_sensitivity ** float(wheel_steps)
        self.distance = min(self.max_distance, max(self.min_distance, self.distance * factor))

    def pan(self, horizontal: float, vertical: float, delta_time: float = 1.0) -> None:
        amount = self.move_speed * max(0.0, float(delta_time))
        self.target = self.target + self.right * (float(horizontal) * amount)
        self.target = self.target + Vector3.UP * (float(vertical) * amount)

    def move(self, horizontal: float, forward: float, vertical: float, delta_time: float) -> None:
        amount = self.move_speed * max(0.0, float(delta_time))
        flat_forward = Vector3(self.forward.x, 0.0, self.forward.z).normalized()
        self.target = self.target + self.right * (float(horizontal) * amount)
        self.target = self.target + flat_forward * (float(forward) * amount)
        self.target = self.target + Vector3.UP * (float(vertical) * amount)
