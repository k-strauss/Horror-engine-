"""Création de modèles simples prêts à placer dans l'éditeur."""

from __future__ import annotations

import math

from engine.geometry import (
    MeshComponent,
    create_cube,
    create_cylinder,
    create_plane,
    create_uv_sphere,
)
from engine.math import Quaternion, Transform, Vector3
from engine.scene import DirectionalLightComponent, GameObject, PointLightComponent


OBJECT_TYPES = (
    "cube", "sphere", "cylinder", "floor", "wall",
    "door", "light", "directional_light", "camera", "monster",
)


def _part(
    parent: GameObject,
    name: str,
    mesh,
    position: Vector3 = Vector3.ZERO,
    scale: Vector3 = Vector3.ONE,
    rotation: Quaternion | None = None,
) -> GameObject:
    """Ajoute une pièce de maillage à un prefab composé."""
    child = GameObject(
        name,
        Transform(position, rotation or Quaternion(), scale),
    )
    child.add_component(MeshComponent(mesh))
    parent.add_child(child)
    return child


def create_editor_object(kind: str, index: int = 1) -> GameObject:
    """Construit un objet ou prefab de base ; les éléments spéciaux sont visuels.

    Les repères Lumière et Caméra ne sont pas encore des sources lumineuses
    ni des caméras de jeu fonctionnelles : leurs composants dédiés arriveront
    avec les systèmes de rendu et de gameplay.
    """
    if kind not in OBJECT_TYPES:
        raise ValueError(f"Type d'objet inconnu : {kind!r}")
    if not isinstance(index, int) or isinstance(index, bool) or index < 0:
        raise ValueError("L'index de création doit être un entier positif.")

    row, column = divmod(index, 4)
    spawn = Vector3(column * 1.8, 0.0, row * 1.8)

    if kind == "cube":
        obj = GameObject("Cube")
        obj.add_component(MeshComponent(create_cube()))
    elif kind == "sphere":
        obj = GameObject("Sphère")
        obj.add_component(MeshComponent(create_uv_sphere()))
    elif kind == "cylinder":
        obj = GameObject("Cylindre")
        obj.add_component(MeshComponent(create_cylinder()))
    elif kind == "floor":
        obj = GameObject("Sol")
        obj.add_component(MeshComponent(create_plane(8.0)))
    elif kind == "wall":
        obj = GameObject("Mur")
        obj.transform.position = Vector3(0.0, 1.5, 0.0)
        obj.transform.scale = Vector3(4.0, 3.0, 0.2)
        obj.add_component(MeshComponent(create_cube()))
    elif kind == "door":
        obj = GameObject("Porte")
        _part(obj, "Montant gauche", create_cube(), Vector3(-0.55, 1.1, 0), Vector3(0.12, 2.2, 0.16))
        _part(obj, "Montant droit", create_cube(), Vector3(0.55, 1.1, 0), Vector3(0.12, 2.2, 0.16))
        _part(obj, "Traverse supérieure", create_cube(), Vector3(0, 2.14, 0), Vector3(1.22, 0.12, 0.16))
        _part(obj, "Panneau de porte", create_cube(), Vector3(0, 1.02, 0.035), Vector3(0.96, 1.98, 0.08))
        _part(obj, "Poignée", create_sphere_mesh(), Vector3(0.38, 1.05, 0.11), Vector3(0.07, 0.07, 0.07))
    elif kind == "light":
        obj = GameObject("Lumière ponctuelle")
        obj.add_component(PointLightComponent())
        _part(obj, "Support", create_cylinder(0.07, 0.45), Vector3(0, 1.55, 0))
        _part(obj, "Ampoule", create_uv_sphere(0.24), Vector3(0, 1.92, 0))
        for axis in range(3):
            angle = axis * math.tau / 3
            direction = Vector3(math.cos(angle), 0, math.sin(angle))
            _part(
                obj, f"Rayon {axis + 1}", create_cube(),
                Vector3(direction.x * 0.38, 1.92, direction.z * 0.38),
                Vector3(0.045, 0.045, 0.22),
                Quaternion.from_axis_angle(Vector3.UP, -angle),
            )
    elif kind == "directional_light":
        obj = GameObject("Lumière directionnelle")
        obj.add_component(DirectionalLightComponent())
        marker = _part(obj, "Repère lumineux", create_uv_sphere(0.18))
        marker.get_component(MeshComponent).material.emissive = (0.25, 0.28, 0.4)
    elif kind == "camera":
        obj = GameObject("Caméra (repère visuel)")
        _part(obj, "Boîtier", create_cube(), Vector3.ZERO, Vector3(0.65, 0.42, 0.38))
        _part(
            obj, "Objectif", create_cylinder(0.13, 0.28),
            Vector3(0, 0, 0.29), Vector3.ONE,
            Quaternion.from_axis_angle(Vector3.RIGHT, math.pi / 2),
        )
        _part(obj, "Viseur", create_cube(), Vector3(0, 0.27, -0.02), Vector3(0.24, 0.12, 0.2))
    else:  # monster
        obj = GameObject("Monstre (prototype)")
        _part(obj, "Torse", create_cube(), Vector3(0, 1.15, 0), Vector3(0.62, 1.0, 0.34))
        _part(obj, "Tête", create_uv_sphere(0.34), Vector3(0, 1.92, 0))
        _part(obj, "Œil gauche", create_uv_sphere(0.055), Vector3(-0.13, 1.98, 0.29))
        _part(obj, "Œil droit", create_uv_sphere(0.055), Vector3(0.13, 1.98, 0.29))
        _part(obj, "Bras gauche", create_cylinder(0.11, 0.9), Vector3(-0.43, 1.2, 0), Vector3.ONE, Quaternion.from_axis_angle(Vector3.FORWARD, -0.22))
        _part(obj, "Bras droit", create_cylinder(0.11, 0.9), Vector3(0.43, 1.2, 0), Vector3.ONE, Quaternion.from_axis_angle(Vector3.FORWARD, 0.22))
        _part(obj, "Jambe gauche", create_cube(), Vector3(-0.18, 0.35, 0), Vector3(0.2, 0.7, 0.24))
        _part(obj, "Jambe droite", create_cube(), Vector3(0.18, 0.35, 0), Vector3(0.2, 0.7, 0.24))

    obj.transform.position = obj.transform.position + spawn
    return obj


def create_sphere_mesh():
    """Petite fonction locale pour garder la construction des poignées lisible."""
    return create_uv_sphere(0.5)
