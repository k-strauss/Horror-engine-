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


def point_shadow_matrices(
    position: Vector3,
    near: float = 0.1,
    far: float = 25.0,
) -> tuple[Matrix4, ...]:
    """Construit les six matrices de vue d'une shadow cubemap omnidirectionnelle.

    L'ordre correspond aux faces OpenGL +X, -X, +Y, -Y, +Z, -Z.
    """
    if not isinstance(position, Vector3) or not all(math.isfinite(v) for v in position.to_tuple()):
        raise ValueError("La position de la lumière ponctuelle doit être finie.")
    if isinstance(near, bool) or not isinstance(near, (int, float)):
        raise ValueError("Le plan proche doit être numérique.")
    if isinstance(far, bool) or not isinstance(far, (int, float)):
        raise ValueError("La portée doit être numérique.")
    near, far = float(near), float(far)
    if not math.isfinite(near) or not math.isfinite(far) or near <= 0.0 or far <= near:
        raise ValueError("Les plans de la cubemap doivent vérifier 0 < near < far.")
    projection = Matrix4.perspective(math.pi / 2.0, 1.0, near, far)
    directions = (
        (Vector3(1, 0, 0), Vector3(0, -1, 0)),
        (Vector3(-1, 0, 0), Vector3(0, -1, 0)),
        (Vector3(0, 1, 0), Vector3(0, 0, 1)),
        (Vector3(0, -1, 0), Vector3(0, 0, -1)),
        (Vector3(0, 0, 1), Vector3(0, -1, 0)),
        (Vector3(0, 0, -1), Vector3(0, -1, 0)),
    )
    return tuple(
        projection @ Matrix4.look_at(position, position + direction, up)
        for direction, up in directions
    )


__all__ = ["directional_shadow_matrix", "point_shadow_matrices"]
