"""Calculs indépendants du contexte OpenGL pour les ombres directionnelles."""
from __future__ import annotations

import math

from engine.math import Matrix4, Vector3


def directional_shadow_matrix(
    direction: Vector3,
    target: Vector3 = Vector3.ZERO,
    extent: float = 24.0,
) -> Matrix4:
    """Construit la matrice lumière orthographique pour un shadow map directionnel.

    La direction représente le sens de propagation des rayons lumineux.
    Le volume est centré sur target et couvre un cube de côté 2 * extent.
    """
    if not isinstance(direction, Vector3) or not all(math.isfinite(v) for v in direction.to_tuple()):
        raise ValueError("La direction de l'ombre doit être un vecteur fini.")
    direction_length_squared = direction.length_squared()
    if not math.isfinite(direction_length_squared) or direction_length_squared <= 1e-12:
        raise ValueError("La direction de l'ombre doit avoir une longueur finie et non nulle.")
    if not isinstance(target, Vector3) or not all(math.isfinite(v) for v in target.to_tuple()):
        raise ValueError("La cible de l'ombre doit être un vecteur fini.")
    if isinstance(extent, bool) or not isinstance(extent, (int, float)):
        raise ValueError("L'étendue des ombres doit être numérique.")
    extent = float(extent)
    if not math.isfinite(extent) or not 1.0 <= extent <= 10000.0:
        raise ValueError("L'étendue des ombres doit être comprise entre 1 et 10000.")

    ray_direction = direction.normalized()
    eye = target - ray_direction * (extent * 2.0)
    up = Vector3(0.0, 0.0, 1.0) if abs(ray_direction.dot(Vector3.UP)) > 0.98 else Vector3.UP
    light_view = Matrix4.look_at(eye, target, up)
    light_projection = Matrix4.orthographic(
        -extent, extent, -extent, extent, 0.1, extent * 4.0
    )
    return light_projection @ light_view


__all__ = ["directional_shadow_matrix"]
