"""Calculs géométriques indépendants du rendu pour les gizmos 3D."""
from __future__ import annotations

import math
from collections.abc import Mapping

from engine.math import Vector3


AXES = {
    "X": Vector3.RIGHT,
    "Y": Vector3.UP,
    "Z": Vector3(0.0, 0.0, 1.0),
}


class GizmoMath:
    """Petites fonctions testables pour la sélection et le glisser-déposer."""

    @staticmethod
    def closest_axis(
        mouse: tuple[float, float],
        center: tuple[float, float],
        endpoints: Mapping[str, tuple[float, float]],
        *,
        threshold: float = 14.0,
        allowed: tuple[str, ...] = ("X", "Y", "Z"),
    ) -> tuple[str, tuple[float, float]] | None:
        """Renvoie l'axe dont le segment projeté est le plus proche de la souris."""
        if threshold <= 0:
            raise ValueError("Le seuil de sélection doit être positif.")
        best = None
        best_distance = threshold
        for name in allowed:
            endpoint = endpoints.get(name)
            if endpoint is None:
                continue
            vx, vy = endpoint[0] - center[0], endpoint[1] - center[1]
            length_squared = vx * vx + vy * vy
            if length_squared <= 1e-8:
                continue
            t = max(0.0, min(1.0, (
                (mouse[0] - center[0]) * vx + (mouse[1] - center[1]) * vy
            ) / length_squared))
            closest = (center[0] + t * vx, center[1] + t * vy)
            distance = math.hypot(mouse[0] - closest[0], mouse[1] - closest[1])
            if distance < best_distance:
                best_distance = distance
                best = (name, (vx, vy))
        return best

    @staticmethod
    def projected_amount(
        start: tuple[float, float],
        current: tuple[float, float],
        screen_axis: tuple[float, float],
        world_length: float = 1.25,
    ) -> float:
        """Convertit le déplacement souris en distance le long d'un axe projeté."""
        vx, vy = screen_axis
        length_squared = vx * vx + vy * vy
        if length_squared <= 1e-8 or world_length <= 0:
            return 0.0
        dx, dy = current[0] - start[0], current[1] - start[1]
        return ((dx * vx + dy * vy) / length_squared) * world_length

    @staticmethod
    def rotation_delta(
        center: tuple[float, float],
        start: tuple[float, float],
        current: tuple[float, float],
    ) -> float:
        """Angle signé en radians entre deux positions autour du centre écran."""
        ax, ay = start[0] - center[0], center[1] - start[1]
        bx, by = current[0] - center[0], center[1] - current[1]
        if math.hypot(ax, ay) <= 1e-6 or math.hypot(bx, by) <= 1e-6:
            return 0.0
        return math.atan2(ax * by - ay * bx, ax * bx + ay * by)

    @staticmethod
    def snapped(value: float, increment: float, enabled: bool) -> float:
        """Arrondit une valeur à un pas si l'accrochage est activé."""
        if not enabled:
            return value
        if not math.isfinite(increment) or increment <= 0:
            raise ValueError("Le pas d'accrochage doit être fini et positif.")
        return round(value / increment) * increment

    @staticmethod
    def scale_factor(amount: float, sensitivity: float = 0.01) -> float:
        """Facteur multiplicatif positif, plus naturel qu'une échelle additive."""
        if not math.isfinite(amount) or not math.isfinite(sensitivity) or sensitivity <= 0:
            raise ValueError("Les paramètres d'échelle doivent être finis et valides.")
        return min(100.0, max(0.01, math.exp(max(-20.0, min(20.0, amount * sensitivity)))))
