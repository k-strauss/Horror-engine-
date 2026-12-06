"""Composants de collision et de corps rigide."""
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


class RigidBodyComponent(Component):
    """Corps dynamique ou cinématique soumis au solveur physique."""

    def __init__(
        self,
        mass: float = 1.0,
        *,
        use_gravity: bool = True,
        is_kinematic: bool = False,
        restitution: float = 0.05,
        friction: float = 0.6,
        linear_damping: float = 0.02,
        velocity: Vector3 = Vector3.ZERO,
    ) -> None:
        super().__init__()
        self._mass = 1.0
        self._restitution = 0.05
        self._friction = 0.6
        self._linear_damping = 0.02
        self.mass = mass
        self.use_gravity = bool(use_gravity)
        self.is_kinematic = bool(is_kinematic)
        self.restitution = restitution
        self.friction = friction
        self.linear_damping = linear_damping
        self.velocity = velocity

    @property
    def mass(self) -> float:
        return self._mass

    @mass.setter
    def mass(self, value: float) -> None:
        value = _finite(value, "La masse")
        if value <= 0.0 or value > 1_000_000.0:
            raise ValueError("La masse doit être comprise entre 0 et 1 000 000.")
        self._mass = value

    @property
    def restitution(self) -> float:
        return self._restitution

    @restitution.setter
    def restitution(self, value: float) -> None:
        value = _finite(value, "La restitution")
        if not 0.0 <= value <= 1.0:
            raise ValueError("La restitution doit être comprise entre 0 et 1.")
        self._restitution = value

    @property
    def friction(self) -> float:
        return self._friction

    @friction.setter
    def friction(self, value: float) -> None:
        value = _finite(value, "Le frottement")
        if not 0.0 <= value <= 1.0:
            raise ValueError("Le frottement doit être compris entre 0 et 1.")
        self._friction = value

    @property
    def linear_damping(self) -> float:
        return self._linear_damping

    @linear_damping.setter
    def linear_damping(self, value: float) -> None:
        value = _finite(value, "L'amortissement")
        if not 0.0 <= value <= 20.0:
            raise ValueError("L'amortissement doit être compris entre 0 et 20.")
        self._linear_damping = value

    @property
    def velocity(self) -> Vector3:
        return self._velocity

    @velocity.setter
    def velocity(self, value: Vector3) -> None:
        if not isinstance(value, Vector3):
            raise TypeError("La vitesse doit être un Vector3.")
        if not all(math.isfinite(v) for v in value.to_tuple()):
            raise ValueError("La vitesse doit contenir des valeurs finies.")
        self._velocity = value

    @property
    def inverse_mass(self) -> float:
        return 0.0 if self.is_kinematic else 1.0 / self.mass


class BoxColliderComponent(Component):
    """Collider boîte axis-aligned. La rotation n'est pas encore prise en compte."""

    def __init__(
        self,
        size: Vector3 = Vector3.ONE,
        *,
        offset: Vector3 = Vector3.ZERO,
        is_trigger: bool = False,
    ) -> None:
        super().__init__()
        self.size = size
        self.offset = offset
        self.is_trigger = bool(is_trigger)

    @staticmethod
    def _valid_vector(value: Vector3, label: str, *, positive: bool = False) -> Vector3:
        if not isinstance(value, Vector3):
            raise TypeError(f"{label} doit être un Vector3.")
        values = value.to_tuple()
        if not all(math.isfinite(v) for v in values):
            raise ValueError(f"{label} doit contenir des valeurs finies.")
        if positive and any(v <= 0.0 for v in values):
            raise ValueError(f"Chaque dimension de {label} doit être positive.")
        return value

    @property
    def size(self) -> Vector3:
        return self._size

    @size.setter
    def size(self, value: Vector3) -> None:
        self._size = self._valid_vector(value, "La taille du collider", positive=True)

    @property
    def offset(self) -> Vector3:
        return self._offset

    @offset.setter
    def offset(self, value: Vector3) -> None:
        self._offset = self._valid_vector(value, "Le décalage du collider")
