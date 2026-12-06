"""Caméra perspective à la première personne."""
from __future__ import annotations

import math
from engine.math import Matrix4, Vector3


class FirstPersonCamera:
    def __init__(self, field_of_view: float = 75.0, near: float = 0.05, far: float = 500.0) -> None:
        self.position = Vector3.ZERO
        self.yaw = 0.0
        self.pitch = 0.0
        self.field_of_view = float(field_of_view)
        self.near = float(near)
        self.far = float(far)

    @property
    def forward(self) -> Vector3:
        cp = math.cos(self.pitch)
        return Vector3(math.sin(self.yaw) * cp, math.sin(self.pitch), -math.cos(self.yaw) * cp).normalized()

    @property
    def right(self) -> Vector3:
        return self.forward.cross(Vector3.UP).normalized()

    def rotate(self, delta_x: float, delta_y: float, sensitivity: float) -> None:
        self.yaw -= float(delta_x) * sensitivity
        self.pitch = max(math.radians(-89.0), min(math.radians(89.0), self.pitch - float(delta_y) * sensitivity))

    def view_matrix(self) -> Matrix4:
        return Matrix4.look_at(self.position, self.position + self.forward, Vector3.UP)

    def projection_matrix(self, width: int, height: int) -> Matrix4:
        if width <= 0 or height <= 0:
            raise ValueError("La taille du viewport doit être positive.")
        return Matrix4.perspective(math.radians(self.field_of_view), width / height, self.near, self.far)
