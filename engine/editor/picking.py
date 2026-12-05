"""Outils de sélection spatiale par intersection rayon/boîte englobante."""
from __future__ import annotations
from engine.math import Vector3

def ray_aabb_distance(origin: Vector3, direction: Vector3, minimum: Vector3, maximum: Vector3) -> float | None:
    """Retourne la distance du premier contact, ou None si le rayon manque la boîte."""
    direction = direction.normalized()
    if direction.length_squared() <= 1e-12:
        raise ValueError("La direction du rayon ne peut pas être nulle.")
    near, far = 0.0, float("inf")
    for start, delta, low, high in zip(origin.to_tuple(), direction.to_tuple(), minimum.to_tuple(), maximum.to_tuple()):
        if abs(delta) <= 1e-12:
            if start < low or start > high:
                return None
            continue
        first, second = (low - start) / delta, (high - start) / delta
        if first > second:
            first, second = second, first
        near, far = max(near, first), min(far, second)
        if near > far:
            return None
    return near if far >= 0.0 else None
