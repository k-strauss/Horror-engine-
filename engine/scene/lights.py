"""Composants de sources lumineuses utilisables dans une scène."""
from __future__ import annotations

import math

from engine.math import Vector3
from .component import Component


def _color(value: tuple[float, float, float]) -> tuple[float, float, float]:
    if not isinstance(value, (tuple, list)) or len(value) != 3:
        raise ValueError("La couleur d'une lumière doit contenir trois composantes.")
    if any(isinstance(channel, bool) or not isinstance(channel, (int, float)) for channel in value):
        raise ValueError("Chaque composante de couleur doit être numérique.")
    result = tuple(float(channel) for channel in value)
    if not all(math.isfinite(channel) and 0.0 <= channel <= 100.0 for channel in result):
        raise ValueError("La couleur d'une lumière doit être finie et comprise entre 0 et 100.")
    return result


def _intensity(value: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("L'intensité doit être numérique.")
    result = float(value)
    if not math.isfinite(result) or not 0.0 <= result <= 100000.0:
        raise ValueError("L'intensité doit être comprise entre 0 et 100000.")
    return result


class DirectionalLightComponent(Component):
    """Lumière directionnelle globale, comme le soleil ou la lune."""

    def __init__(
        self,
        direction: Vector3 = Vector3(-0.45, -0.85, -0.35),
        color: tuple[float, float, float] = (1.0, 0.96, 0.88),
        intensity: float = 2.0,
    ) -> None:
        super().__init__()
        if (
            not isinstance(direction, Vector3)
            or not all(math.isfinite(value) for value in direction.to_tuple())
            or direction.length_squared() <= 1e-12
        ):
            raise ValueError("La direction de la lumière doit être un vecteur fini non nul.")
        self.direction = direction.normalized()
        self.color = _color(color)
        self.intensity = _intensity(intensity)


class PointLightComponent(Component):
    """Lumière ponctuelle avec atténuation par distance."""

    def __init__(
        self,
        color: tuple[float, float, float] = (1.0, 0.82, 0.62),
        intensity: float = 8.0,
        range: float = 8.0,
    ) -> None:
        super().__init__()
        self.color = _color(color)
        self.intensity = _intensity(intensity)
        if isinstance(range, bool) or not isinstance(range, (int, float)):
            raise ValueError("La portée doit être numérique.")
        self.range = float(range)
        if not math.isfinite(self.range) or not 0.1 <= self.range <= 10000.0:
            raise ValueError("La portée doit être comprise entre 0,1 et 10000.")
