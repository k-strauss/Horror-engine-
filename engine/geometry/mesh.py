"""Données CPU des maillages 3D utilisées par HORROR ENGINE."""

from __future__ import annotations

from dataclasses import dataclass
import math

from engine.math import Vector3


@dataclass(frozen=True, slots=True)
class Bounds3:
    """Boîte englobante axis-alignée d'un maillage."""

    minimum: Vector3
    maximum: Vector3

    @property
    def size(self) -> Vector3:
        return self.maximum - self.minimum

    @property
    def center(self) -> Vector3:
        return (self.minimum + self.maximum) * 0.5


@dataclass(frozen=True, slots=True)
class MeshData:
    """Maillage triangulé indépendant de l'API graphique.

    Les sommets, normales et UV utilisent le même index. Les indices décrivent
    des triangles et leur ordre est conservé pour le sens de face (winding).
    """

    positions: tuple[Vector3, ...]
    indices: tuple[int, ...]
    normals: tuple[Vector3, ...] = ()
    uvs: tuple[tuple[float, float], ...] = ()
    name: str = "Mesh"

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("Le nom du maillage ne peut pas être vide.")
        if not self.positions:
            raise ValueError("Un maillage doit contenir au moins un sommet.")
        if not self.indices or len(self.indices) % 3 != 0:
            raise ValueError("Les indices doivent définir au moins un triangle complet.")
        for position in self.positions:
            if not isinstance(position, Vector3) or not all(
                math.isfinite(value) for value in position.to_tuple()
            ):
                raise ValueError("Chaque position doit être un Vector3 fini.")
        if any(
            not isinstance(index, int) or isinstance(index, bool)
            or index < 0 or index >= len(self.positions)
            for index in self.indices
        ):
            raise ValueError("Un indice de maillage référence un sommet invalide.")
        if self.normals:
            if len(self.normals) != len(self.positions):
                raise ValueError("Il faut une normale par sommet.")
            for normal in self.normals:
                if not isinstance(normal, Vector3) or not all(
                    math.isfinite(value) for value in normal.to_tuple()
                ):
                    raise ValueError("Chaque normale doit être un Vector3 fini.")
                if normal.length_squared() <= 1e-12:
                    raise ValueError("Une normale ne peut pas être nulle.")
        if self.uvs:
            if len(self.uvs) != len(self.positions):
                raise ValueError("Il faut une coordonnée UV par sommet.")
            for uv in self.uvs:
                if (
                    not isinstance(uv, (tuple, list)) or len(uv) != 2
                    or not all(
                        isinstance(value, (int, float))
                        and not isinstance(value, bool) and math.isfinite(value)
                        for value in uv
                    )
                ):
                    raise ValueError("Chaque coordonnée UV doit contenir deux nombres finis.")

    @property
    def vertex_count(self) -> int:
        return len(self.positions)

    @property
    def triangle_count(self) -> int:
        return len(self.indices) // 3

    @property
    def bounds(self) -> Bounds3:
        """Calcule les bornes à partir des positions."""
        return Bounds3(
            Vector3(
                min(point.x for point in self.positions),
                min(point.y for point in self.positions),
                min(point.z for point in self.positions),
            ),
            Vector3(
                max(point.x for point in self.positions),
                max(point.y for point in self.positions),
                max(point.z for point in self.positions),
            ),
        )

    def flattened_positions(self) -> tuple[float, ...]:
        """Retourne les positions sous forme x, y, z, prête à être transférée."""
        return tuple(value for point in self.positions for value in point.to_tuple())

    def flattened_normals(self) -> tuple[float, ...]:
        """Retourne les normales aplaties, ou un tuple vide si elles sont absentes."""
        return tuple(value for normal in self.normals for value in normal.to_tuple())

    def flattened_uvs(self) -> tuple[float, ...]:
        """Retourne les UV aplatis, ou un tuple vide si elles sont absentes."""
        return tuple(value for uv in self.uvs for value in uv)
