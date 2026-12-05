"""Générateurs de primitives triangulées pour les scènes 3D."""

from __future__ import annotations

import math

from engine.math import Vector3
from .mesh import MeshData


def _validate_size(value: float, label: str = "taille") -> float:
    if (
        not isinstance(value, (int, float)) or isinstance(value, bool)
        or not math.isfinite(value) or value <= 0
    ):
        raise ValueError(f"La {label} doit être un nombre fini strictement positif.")
    return float(value)


def create_cube(size: float = 1.0) -> MeshData:
    """Crée un cube centré, avec normales plates et UV par face."""
    half = _validate_size(size) * 0.5
    faces = (
        (Vector3(0, 0, half), Vector3.RIGHT, Vector3.UP),
        (Vector3(0, 0, -half), Vector3(-1, 0, 0), Vector3.UP),
        (Vector3(half, 0, 0), Vector3(0, 0, -1), Vector3.UP),
        (Vector3(-half, 0, 0), Vector3(0, 0, 1), Vector3.UP),
        (Vector3(0, half, 0), Vector3.RIGHT, Vector3(0, 0, -1)),
        (Vector3(0, -half, 0), Vector3.RIGHT, Vector3(0, 0, 1)),
    )
    positions: list[Vector3] = []
    normals: list[Vector3] = []
    uvs: list[tuple[float, float]] = []
    indices: list[int] = []
    face_uvs = ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))

    for center, axis_u, axis_v in faces:
        base = len(positions)
        positions.extend((
            center - axis_u * half - axis_v * half,
            center + axis_u * half - axis_v * half,
            center + axis_u * half + axis_v * half,
            center - axis_u * half + axis_v * half,
        ))
        normal = axis_u.cross(axis_v).normalized()
        normals.extend((normal,) * 4)
        uvs.extend(face_uvs)
        indices.extend((base, base + 1, base + 2, base, base + 2, base + 3))

    return MeshData(tuple(positions), tuple(indices), tuple(normals), tuple(uvs), "Cube")


def create_plane(size: float = 1.0) -> MeshData:
    """Crée un plan carré horizontal, centré à l'origine et orienté vers +Y."""
    half = _validate_size(size) * 0.5
    positions = (
        Vector3(-half, 0, half),
        Vector3(half, 0, half),
        Vector3(half, 0, -half),
        Vector3(-half, 0, -half),
    )
    return MeshData(
        positions=positions,
        indices=(0, 1, 2, 0, 2, 3),
        normals=(Vector3.UP,) * 4,
        uvs=((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)),
        name="Plane",
    )


def create_uv_sphere(radius: float = 0.5, segments: int = 24, rings: int = 16) -> MeshData:
    """Crée une sphère UV avec normales lissées et coordonnées de texture."""
    radius = _validate_size(radius, "rayon")
    if not isinstance(segments, int) or isinstance(segments, bool) or segments < 3:
        raise ValueError("Une sphère doit avoir au moins 3 segments.")
    if not isinstance(rings, int) or isinstance(rings, bool) or rings < 2:
        raise ValueError("Une sphère doit avoir au moins 2 anneaux.")

    positions: list[Vector3] = []
    normals: list[Vector3] = []
    uvs: list[tuple[float, float]] = []
    indices: list[int] = []

    for ring in range(rings + 1):
        v = ring / rings
        theta = v * math.pi
        sin_theta, cos_theta = math.sin(theta), math.cos(theta)
        for segment in range(segments + 1):
            u = segment / segments
            phi = u * math.tau
            normal = Vector3(
                sin_theta * math.cos(phi),
                cos_theta,
                sin_theta * math.sin(phi),
            ).normalized()
            normals.append(normal)
            positions.append(normal * radius)
            uvs.append((u, v))

    row_length = segments + 1
    for ring in range(rings):
        for segment in range(segments):
            a = ring * row_length + segment
            b = a + row_length
            indices.extend((a, a + 1, b, a + 1, b + 1, b))

    return MeshData(
        tuple(positions), tuple(indices), tuple(normals), tuple(uvs), "UV Sphere"
    )


def create_cylinder(radius: float = 0.5, height: float = 1.0, segments: int = 24) -> MeshData:
    """Crée un cylindre fermé, centré, avec normales latérales lissées."""
    radius = _validate_size(radius, "rayon")
    height = _validate_size(height, "hauteur")
    if not isinstance(segments, int) or isinstance(segments, bool) or segments < 3:
        raise ValueError("Un cylindre doit avoir au moins 3 segments.")

    half_height = height * 0.5
    positions: list[Vector3] = []
    normals: list[Vector3] = []
    uvs: list[tuple[float, float]] = []
    indices: list[int] = []

    # Surface latérale : deux sommets par segment pour conserver les UV.
    for index in range(segments + 1):
        angle = math.tau * index / segments
        x, z = math.cos(angle), math.sin(angle)
        normal = Vector3(x, 0.0, z)
        positions.extend((
            Vector3(radius * x, -half_height, radius * z),
            Vector3(radius * x, half_height, radius * z),
        ))
        normals.extend((normal, normal))
        uvs.extend(((index / segments, 0.0), (index / segments, 1.0)))

    for index in range(segments):
        bottom = index * 2
        top = bottom + 1
        next_bottom = bottom + 2
        next_top = bottom + 3
        indices.extend((bottom, top, next_bottom, next_bottom, top, next_top))

    # Dessus et dessous : sommets indépendants pour des normales plates.
    top_center = len(positions)
    positions.append(Vector3(0, half_height, 0))
    normals.append(Vector3.UP)
    uvs.append((0.5, 0.5))
    bottom_center = len(positions)
    positions.append(Vector3(0, -half_height, 0))
    normals.append(Vector3(0, -1, 0))
    uvs.append((0.5, 0.5))

    top_ring = len(positions)
    for index in range(segments):
        angle = math.tau * index / segments
        x, z = math.cos(angle), math.sin(angle)
        positions.append(Vector3(radius * x, half_height, radius * z))
        normals.append(Vector3.UP)
        uvs.append((0.5 + 0.5 * x, 0.5 + 0.5 * z))
    bottom_ring = len(positions)
    for index in range(segments):
        angle = math.tau * index / segments
        x, z = math.cos(angle), math.sin(angle)
        positions.append(Vector3(radius * x, -half_height, radius * z))
        normals.append(Vector3(0, -1, 0))
        uvs.append((0.5 + 0.5 * x, 0.5 + 0.5 * z))

    for index in range(segments):
        following = (index + 1) % segments
        indices.extend((
            top_center, top_ring + following, top_ring + index,
            bottom_center, bottom_ring + index, bottom_ring + following,
        ))

    return MeshData(tuple(positions), tuple(indices), tuple(normals), tuple(uvs), "Cylinder")
