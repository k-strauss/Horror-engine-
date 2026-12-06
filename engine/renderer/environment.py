"""Conversion de panoramas équirectangulaires en faces de cubemap pour l'IBL."""
from __future__ import annotations

import math


_FACE_NAMES = ("+X", "-X", "+Y", "-Y", "+Z", "-Z")


def face_direction(face: str, u: float, v: float) -> tuple[float, float, float]:
    """Retourne la direction normalisée correspondant à un pixel de face."""
    if face not in _FACE_NAMES:
        raise ValueError("Face de cubemap inconnue.")
    directions = {
        "+X": (1.0, -v, -u),
        "-X": (-1.0, -v, u),
        "+Y": (u, 1.0, v),
        "-Y": (u, -1.0, -v),
        "+Z": (u, -v, 1.0),
        "-Z": (-u, -v, -1.0),
    }
    x, y, z = directions[face]
    length = math.sqrt(x * x + y * y + z * z)
    return x / length, y / length, z / length


def direction_to_equirectangular_uv(direction: tuple[float, float, float]) -> tuple[float, float]:
    """Projette une direction 3D normalisée vers les UV d'un panorama."""
    x, y, z = direction
    length = math.sqrt(x * x + y * y + z * z)
    if not math.isfinite(length) or length <= 1e-12:
        raise ValueError("La direction du panorama doit être finie et non nulle.")
    x, y, z = x / length, y / length, z / length
    u = (math.atan2(z, x) / (2.0 * math.pi) + 0.5) % 1.0
    v = 0.5 - math.asin(max(-1.0, min(1.0, y))) / math.pi
    return u, max(0.0, min(1.0, v))


def equirectangular_face_pixels(surface, face: str, size: int = 128) -> bytes:
    """Échantillonne une surface pygame RGB/RGBA pour produire une face RGB."""
    if size < 4 or size > 2048:
        raise ValueError("La taille d'une face doit être comprise entre 4 et 2048.")
    width, height = surface.get_size()
    if width < 2 or height < 2 or width < height * 2:
        raise ValueError("Le panorama doit être équirectangulaire (largeur >= 2 × hauteur).")
    output = bytearray()
    for py in range(size):
        v = 1.0 - 2.0 * ((py + 0.5) / size)
        for px in range(size):
            u = 2.0 * ((px + 0.5) / size) - 1.0
            direction = face_direction(face, u, v)
            tex_u, tex_v = direction_to_equirectangular_uv(direction)
            sx = min(width - 1, int(tex_u * width))
            sy = min(height - 1, int(tex_v * height))
            color = surface.get_at((sx, sy))
            output.extend((int(color[0]), int(color[1]), int(color[2])))
    return bytes(output)


def procedural_face_pixels(face: str, size: int = 64) -> bytes:
    """Construit un environnement de secours sombre, sans fichier externe."""
    if size < 4 or size > 2048:
        raise ValueError("La taille d'une face doit être comprise entre 4 et 2048.")
    output = bytearray()
    for py in range(size):
        v = 1.0 - 2.0 * ((py + 0.5) / size)
        for px in range(size):
            u = 2.0 * ((px + 0.5) / size) - 1.0
            _, y, _ = face_direction(face, u, v)
            if y >= 0.0:
                t = min(1.0, y)
                rgb = (18 + int(28 * t), 25 + int(36 * t), 34 + int(48 * t))
            else:
                t = min(1.0, -y)
                rgb = (25 - int(12 * t), 29 - int(15 * t), 34 - int(17 * t))
            output.extend(rgb)
    return bytes(output)


def cubemap_faces_from_surface(surface, size: int = 128) -> tuple[bytes, ...]:
    """Convertit un panorama en six faces dans l'ordre OpenGL."""
    return tuple(equirectangular_face_pixels(surface, face, size) for face in _FACE_NAMES)


def procedural_cubemap_faces(size: int = 64) -> tuple[bytes, ...]:
    """Renvoie les six faces de l'environnement de secours."""
    return tuple(procedural_face_pixels(face, size) for face in _FACE_NAMES)
