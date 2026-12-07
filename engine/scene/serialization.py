"""Sauvegarde et chargement sûrs des scènes HORROR ENGINE au format JSON."""
from __future__ import annotations

import json
import math
import os
from pathlib import Path
import tempfile
from uuid import UUID
from typing import Any

from engine.geometry import MeshComponent, MeshData
from engine.material import Material
from engine.math import Quaternion, Transform, Vector3
from .game_object import GameObject
from .scene import Scene
from .lights import DirectionalLightComponent, PointLightComponent
from .audio import AudioSourceComponent
from engine.physics import BoxColliderComponent, RigidBodyComponent
from engine.gameplay.components import InteractableComponent, PlayerControllerComponent
from engine.gameplay.ai_components import HealthComponent, MonsterAIComponent
from engine.gameplay.inventory import InventoryComponent, ItemPickupComponent, LockedDoorComponent
from engine.gameplay.navigation_world import NavigationSurfaceComponent, NavigationObstacleComponent, NavigationLinkComponent
from engine.gameplay.horror import HorrorLightFlickerComponent

_FORMAT = "horror_engine_scene"
_VERSION = 10
_MAX_FILE_BYTES = 50 * 1024 * 1024
_MAX_OBJECTS = 10000
_MAX_VERTICES_PER_MESH = 2_000_000
_MAX_DEPTH = 256


class SceneSerializer:
    """Sérialise les scènes et les maillages sans dépendre d'un contexte OpenGL.

    Version 10 ajoute les GUID de textures et de sons ; version 9 ajoute les composants de scintillement horrifique ; version 8 ajoute les surfaces, obstacles et liens de navigation ; version 7 ajoute l'inventaire, les objets ramassables et les portes verrouillées ; version 6 ajoute la santé et l'IA des monstres ; version 5 ajoute le contrôleur joueur et les objets interactifs ; la version 4 ajoute les composants physiques ; la version 3 ajoute les sources audio aux identifiants, transformations, hiérarchies,
    maillages, matériaux PBR et lumières. Les versions 1 à 9 restent prises en charge.
    Les composants inconnus sont refusés explicitement pour éviter toute perte silencieuse.
    """

    @staticmethod
    def _vector(value: Vector3) -> list[float]:
        values = value.to_tuple()
        if not all(math.isfinite(float(item)) for item in values):
            raise ValueError("Une transformation contient une valeur non finie.")
        return [float(item) for item in values]

    @classmethod
    def _encode_mesh(cls, mesh: MeshData) -> dict[str, Any]:
        if mesh.vertex_count > _MAX_VERTICES_PER_MESH:
            raise ValueError("Le maillage dépasse la limite de sommets autorisée.")
        return {
            "name": mesh.name,
            "positions": [cls._vector(item) for item in mesh.positions],
            "indices": list(mesh.indices),
            "normals": [cls._vector(item) for item in mesh.normals],
            "uvs": [[float(u), float(v)] for u, v in mesh.uvs],
        }

    @classmethod
    def _encode_object(cls, obj: GameObject, seen: set[str], depth: int) -> dict[str, Any]:
        if depth > _MAX_DEPTH:
            raise ValueError("La hiérarchie dépasse la profondeur maximale.")
        if obj.id in seen:
            raise ValueError("La scène contient un identifiant dupliqué ou une boucle.")
        seen.add(obj.id)
        transform = obj.transform
        rotation = transform.rotation.normalized()
        components = []
        for component in obj.components:
            if isinstance(component, MeshComponent):
                components.append({
                    "type": "MeshComponent",
                    "enabled": bool(component.enabled),
                    "mesh": cls._encode_mesh(component.mesh),
                    "asset_guid": component.asset_guid,
                    "source_mesh_index": component.source_mesh_index,
                    "primitive_index": component.primitive_index,
                    "material": {
                        "base_color": list(component.material.base_color),
                        "metallic": component.material.metallic,
                        "roughness": component.material.roughness,
                        "emissive": list(component.material.emissive),
                        "texture_path": component.material.texture_path,
                        "texture_guid": component.material.texture_guid,
                        "uv_tiling": list(component.material.uv_tiling),
                    },
                })
            elif isinstance(component, DirectionalLightComponent):
                components.append({
                    "type": "DirectionalLightComponent",
                    "enabled": bool(component.enabled),
                    "direction": cls._vector(component.direction),
                    "color": list(component.color),
                    "intensity": component.intensity,
                })
            elif isinstance(component, PointLightComponent):
                components.append({
                    "type": "PointLightComponent",
                    "enabled": bool(component.enabled),
                    "color": list(component.color),
                    "intensity": component.intensity,
                    "range": component.range,
                })
            elif isinstance(component, HorrorLightFlickerComponent):
                components.append({
                    "type": "HorrorLightFlickerComponent",
                    "enabled": bool(component.enabled),
                    "strength": component.strength,
                    "frequency": component.frequency,
                    "seed": component.seed,
                })
            elif isinstance(component, AudioSourceComponent):
                components.append({
                    "type": "AudioSourceComponent",
                    "enabled": bool(component.enabled),
                    "sound_path": component.sound_path,
                    "sound_guid": component.sound_guid,
                    "volume": component.volume,
                    "loop": component.loop,
                    "spatial": component.spatial,
                    "min_distance": component.min_distance,
                    "max_distance": component.max_distance,
                    "bus": component.bus,
                    "echo_amount": component.echo_amount,
                    "echo_delay_ms": component.echo_delay_ms,
                })
            elif isinstance(component, BoxColliderComponent):
                components.append({
                    "type": "BoxColliderComponent",
                    "enabled": bool(component.enabled),
                    "size": cls._vector(component.size),
                    "offset": cls._vector(component.offset),
                    "is_trigger": component.is_trigger,
                })
            elif isinstance(component, RigidBodyComponent):
                components.append({
                    "type": "RigidBodyComponent",
                    "enabled": bool(component.enabled),
                    "mass": component.mass,
                    "use_gravity": component.use_gravity,
                    "is_kinematic": component.is_kinematic,
                    "restitution": component.restitution,
                    "friction": component.friction,
                    "linear_damping": component.linear_damping,
                    "velocity": cls._vector(component.velocity),
                })
            elif isinstance(component, NavigationSurfaceComponent):
                components.append({
                    "type": "NavigationSurfaceComponent", "enabled": bool(component.enabled),
                    "region_id": component.region_id,
                    "max_slope_degrees": component.max_slope_degrees,
                })
            elif isinstance(component, NavigationObstacleComponent):
                components.append({
                    "type": "NavigationObstacleComponent", "enabled": bool(component.enabled),
                    "dynamic": component.dynamic,
                })
            elif isinstance(component, NavigationLinkComponent):
                components.append({
                    "type": "NavigationLinkComponent", "enabled": bool(component.enabled),
                    "start": cls._vector(component.start), "end": cls._vector(component.end),
                    "bidirectional": component.bidirectional, "cost": component.cost,
                    "link_id": component.link_id,
                })
            elif isinstance(component, PlayerControllerComponent):
                components.append({
                    "type": "PlayerControllerComponent",
                    "enabled": bool(component.enabled),
                    "walk_speed": component.walk_speed,
                    "sprint_multiplier": component.sprint_multiplier,
                    "jump_speed": component.jump_speed,
                    "eye_height": component.eye_height,
                    "mouse_sensitivity": component.mouse_sensitivity,
                    "field_of_view": component.field_of_view,
                    "interaction_distance": component.interaction_distance,
                })
            elif isinstance(component, HealthComponent):
                components.append({"type": "HealthComponent", "enabled": bool(component.enabled), "maximum": component.maximum, "current": component.current})
            elif isinstance(component, MonsterAIComponent):
                components.append({
                    "type": "MonsterAIComponent", "enabled": bool(component.enabled),
                    "walk_speed": component.walk_speed, "chase_speed": component.chase_speed,
                    "sight_range": component.sight_range, "field_of_view": component.field_of_view,
                    "hearing_range": component.hearing_range, "hearing_occlusion": component.hearing_occlusion, "attack_range": component.attack_range,
                    "attack_damage": component.attack_damage, "attack_cooldown": component.attack_cooldown,
                    "search_duration": component.search_duration,
                    "patrol_points": [cls._vector(point) for point in component.patrol_points],
                })
            elif isinstance(component, InventoryComponent):
                component.validate()
                components.append({
                    "type": "InventoryComponent", "enabled": bool(component.enabled),
                    "max_slots": component.max_slots, "stack_limit": component.stack_limit,
                    "items": dict(component.items),
                })
            elif isinstance(component, ItemPickupComponent):
                components.append({
                    "type": "ItemPickupComponent", "enabled": bool(component.enabled),
                    "item_id": component.item_id, "display_name": component.display_name,
                    "quantity": component.quantity,
                })
            elif isinstance(component, LockedDoorComponent):
                components.append({
                    "type": "LockedDoorComponent", "enabled": bool(component.enabled),
                    "required_item_id": component.required_item_id,
                    "consume_key": component.consume_key, "locked": component.locked,
                    "locked_message": component.locked_message,
                    "unlocked_message": component.unlocked_message,
                })
            elif isinstance(component, InteractableComponent):
                components.append({
                    "type": "InteractableComponent",
                    "enabled": bool(component.enabled),
                    "prompt": component.prompt,
                    "max_distance": component.max_distance,
                    "action": component.action,
                    "open_angle_degrees": component.open_angle_degrees,
                    "is_open": component.is_open,
                })
            else:
                raise TypeError(
                    f"Le composant {type(component).__name__} n'a pas encore de sérialiseur."
                )
        return {
            "id": obj.id,
            "name": obj.name,
            "active": bool(obj.active),
            "transform": {
                "position": cls._vector(transform.position),
                "rotation": [rotation.x, rotation.y, rotation.z, rotation.w],
                "scale": cls._vector(transform.scale),
            },
            "components": components,
            "children": [
                cls._encode_object(child, seen, depth + 1)
                for child in obj.children
            ],
        }

    @classmethod
    def to_dict(cls, scene: Scene) -> dict[str, Any]:
        if not isinstance(scene, Scene):
            raise TypeError("SceneSerializer attend une instance de Scene.")
        seen: set[str] = set()
        objects = [
            cls._encode_object(root, seen, 0)
            for root in scene.root_objects
        ]
        if len(seen) > _MAX_OBJECTS:
            raise ValueError("La scène dépasse la limite de 10 000 objets.")
        return {
            "format": _FORMAT,
            "version": _VERSION,
            "scene": {"id": scene.id, "name": scene.name, "objects": objects},
        }

    @staticmethod
    def _require_mapping(value: Any, label: str) -> dict[str, Any]:
        if not isinstance(value, dict):
            raise ValueError(f"Le champ {label} doit être un objet JSON.")
        return value

    @staticmethod
    def _number(value: Any, label: str) -> float:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(f"Le champ {label} doit être un nombre.")
        result = float(value)
        if not math.isfinite(result):
            raise ValueError(f"Le champ {label} doit être fini.")
        return result

    @classmethod
    def _read_vector(cls, value: Any, label: str) -> Vector3:
        if not isinstance(value, list) or len(value) != 3:
            raise ValueError(f"Le champ {label} doit contenir trois nombres.")
        return Vector3(*(cls._number(item, label) for item in value))

    @classmethod
    def _read_mesh(cls, data: Any) -> MeshData:
        raw = cls._require_mapping(data, "mesh")
        name = raw.get("name")
        positions_raw, indices_raw = raw.get("positions"), raw.get("indices")
        if not isinstance(name, str) or not name.strip():
            raise ValueError("Nom de maillage invalide.")
        if not isinstance(positions_raw, list) or not positions_raw:
            raise ValueError("Le maillage doit contenir des positions.")
        if len(positions_raw) > _MAX_VERTICES_PER_MESH:
            raise ValueError("Le maillage dépasse la limite de sommets autorisée.")
        if not isinstance(indices_raw, list):
            raise ValueError("Les indices du maillage doivent être une liste.")
        positions = tuple(cls._read_vector(item, "position de sommet") for item in positions_raw)
        if any(isinstance(item, bool) or not isinstance(item, int) for item in indices_raw):
            raise ValueError("Les indices du maillage doivent être des entiers.")
        indices = tuple(indices_raw)

        normals_raw = raw.get("normals", [])
        if not isinstance(normals_raw, list):
            raise ValueError("Les normales doivent être une liste.")
        normals = tuple(cls._read_vector(item, "normale") for item in normals_raw)
        uvs_raw = raw.get("uvs", [])
        if not isinstance(uvs_raw, list):
            raise ValueError("Les UV doivent être une liste.")
        uvs = []
        for uv in uvs_raw:
            if not isinstance(uv, list) or len(uv) != 2:
                raise ValueError("Chaque UV doit contenir deux nombres.")
            uvs.append(tuple(cls._number(item, "UV") for item in uv))
        return MeshData(positions, indices, normals, tuple(uvs), name)

    @classmethod
    def _read_object(cls, data: Any, counter: list[int], depth: int = 0, version: int = _VERSION) -> GameObject:
        if depth > _MAX_DEPTH:
            raise ValueError("La hiérarchie dépasse la profondeur maximale.")
        counter[0] += 1
        if counter[0] > _MAX_OBJECTS:
            raise ValueError("La scène dépasse la limite de 10 000 objets.")
        raw = cls._require_mapping(data, "objet")
        object_id, name = raw.get("id"), raw.get("name")
        if not isinstance(object_id, str) or not object_id.strip():
            raise ValueError("Identifiant d'objet invalide.")
        if not isinstance(name, str) or not name.strip():
            raise ValueError("Nom d'objet invalide.")
        active = raw.get("active", True)
        if not isinstance(active, bool):
            raise ValueError("L'état active doit être booléen.")

        transform_data = cls._require_mapping(raw.get("transform"), "transform")
        position = cls._read_vector(transform_data.get("position"), "position")
        scale = cls._read_vector(transform_data.get("scale"), "échelle")
        rotation_raw = transform_data.get("rotation")
        if not isinstance(rotation_raw, list) or len(rotation_raw) != 4:
            raise ValueError("La rotation doit contenir quatre composantes quaternion.")
        rotation = Quaternion(*(cls._number(item, "rotation") for item in rotation_raw))
        if rotation.length() <= 1e-12:
            raise ValueError("Le quaternion de rotation ne peut pas être nul.")
        obj = GameObject(name, Transform(position, rotation.normalized(), scale), object_id)
        obj.active = active

        components = raw.get("components", [])
        if not isinstance(components, list):
            raise ValueError("Les composants doivent être une liste.")
        for component_data in components:
            component_raw = cls._require_mapping(component_data, "composant")
            component_type = component_raw.get("type")
            enabled = component_raw.get("enabled", True)
            if not isinstance(enabled, bool):
                raise ValueError("L'état enabled du composant doit être booléen.")
            if component_type == "MeshComponent":
                material_raw = component_raw.get("material", {})
                material_raw = cls._require_mapping(material_raw, "material")
                base_color = material_raw.get("base_color", [0.72, 0.76, 0.82])
                emissive = material_raw.get("emissive", [0.0, 0.0, 0.0])
                uv_tiling = material_raw.get("uv_tiling", [1.0, 1.0])
                if not isinstance(base_color, list) or not isinstance(emissive, list) or not isinstance(uv_tiling, list):
                    raise ValueError("Les couleurs et le tiling du matériau doivent être des listes.")
                texture_path = material_raw.get("texture_path")
                if texture_path is not None and not isinstance(texture_path, str):
                    raise ValueError("Le chemin de texture doit être une chaîne ou null.")
                material = Material(
                    tuple(cls._number(v, "couleur matériau") for v in base_color),
                    cls._number(material_raw.get("metallic", 0.0), "métallique"),
                    cls._number(material_raw.get("roughness", 0.72), "rugosité"),
                    tuple(cls._number(v, "émission matériau") for v in emissive),
                    texture_path,
                    tuple(cls._number(v, "tiling UV") for v in uv_tiling),
                    material_raw.get("texture_guid") if version >= 10 else None,
                )
                asset_guid = component_raw.get("asset_guid")
                if asset_guid is not None:
                    if not isinstance(asset_guid, str):
                        raise ValueError("Le GUID d'asset du maillage est invalide.")
                    try:
                        asset_guid = str(UUID(asset_guid))
                    except (ValueError, AttributeError) as error:
                        raise ValueError("Le GUID d'asset du maillage est invalide.") from error
                component = MeshComponent(
                    cls._read_mesh(component_raw.get("mesh")), material, asset_guid=asset_guid,
                    source_mesh_index=component_raw.get("source_mesh_index"),
                    primitive_index=component_raw.get("primitive_index"),
                )
            elif component_type == "DirectionalLightComponent":
                component = DirectionalLightComponent(
                    cls._read_vector(component_raw.get("direction"), "direction de lumière"),
                    tuple(cls._number(v, "couleur lumière") for v in component_raw.get("color", [1, 1, 1])),
                    cls._number(component_raw.get("intensity", 2.0), "intensité lumière"),
                )
            elif component_type == "PointLightComponent":
                component = PointLightComponent(
                    tuple(cls._number(v, "couleur lumière") for v in component_raw.get("color", [1, 1, 1])),
                    cls._number(component_raw.get("intensity", 8.0), "intensité lumière"),
                    cls._number(component_raw.get("range", 8.0), "portée lumière"),
                )
            elif component_type == "HorrorLightFlickerComponent" and version >= 9:
                component = HorrorLightFlickerComponent(
                    strength=cls._number(component_raw.get("strength", 0.28), "force scintillement"),
                    frequency=cls._number(component_raw.get("frequency", 7.0), "fréquence scintillement"),
                    seed=component_raw.get("seed", 1),
                )
            elif component_type == "AudioSourceComponent" and version >= 3:
                component = AudioSourceComponent(
                    sound_path=component_raw.get("sound_path", ""),
                    volume=cls._number(component_raw.get("volume", 1.0), "volume audio"),
                    loop=component_raw.get("loop", False),
                    spatial=component_raw.get("spatial", True),
                    min_distance=cls._number(component_raw.get("min_distance", 1.0), "distance audio minimale"),
                    max_distance=cls._number(component_raw.get("max_distance", 20.0), "distance audio maximale"),
                    bus=component_raw.get("bus", "SFX"),
                    echo_amount=cls._number(component_raw.get("echo_amount", 0.0), "quantité d'écho"),
                    echo_delay_ms=component_raw.get("echo_delay_ms", 180),
                    sound_guid=component_raw.get("sound_guid") if version >= 10 else None,
                )
            elif component_type == "BoxColliderComponent" and version >= 4:
                trigger = component_raw.get("is_trigger", False)
                if not isinstance(trigger, bool):
                    raise ValueError("is_trigger doit être booléen.")
                component = BoxColliderComponent(
                    cls._read_vector(component_raw.get("size", [1, 1, 1]), "taille collider"),
                    offset=cls._read_vector(component_raw.get("offset", [0, 0, 0]), "décalage collider"),
                    is_trigger=trigger,
                )
            elif component_type == "RigidBodyComponent" and version >= 4:
                use_gravity = component_raw.get("use_gravity", True)
                is_kinematic = component_raw.get("is_kinematic", False)
                if not isinstance(use_gravity, bool) or not isinstance(is_kinematic, bool):
                    raise ValueError("Les options du corps rigide doivent être booléennes.")
                component = RigidBodyComponent(
                    mass=cls._number(component_raw.get("mass", 1.0), "masse"),
                    use_gravity=use_gravity,
                    is_kinematic=is_kinematic,
                    restitution=cls._number(component_raw.get("restitution", 0.05), "restitution"),
                    friction=cls._number(component_raw.get("friction", 0.6), "frottement"),
                    linear_damping=cls._number(component_raw.get("linear_damping", 0.02), "amortissement"),
                    velocity=cls._read_vector(component_raw.get("velocity", [0, 0, 0]), "vitesse"),
                )
            elif component_type == "NavigationSurfaceComponent" and version >= 8:
                component = NavigationSurfaceComponent(
                    component_raw.get("region_id", "default"),
                    max_slope_degrees=cls._number(component_raw.get("max_slope_degrees", 45.0), "pente de navigation"),
                )
            elif component_type == "NavigationObstacleComponent" and version >= 8:
                dynamic = component_raw.get("dynamic", True)
                if not isinstance(dynamic, bool):
                    raise ValueError("dynamic doit être booléen.")
                component = NavigationObstacleComponent(dynamic=dynamic)
            elif component_type == "NavigationLinkComponent" and version >= 8:
                bidirectional = component_raw.get("bidirectional", True)
                if not isinstance(bidirectional, bool):
                    raise ValueError("bidirectional doit être booléen.")
                component = NavigationLinkComponent(
                    cls._read_vector(component_raw.get("start"), "départ du lien"),
                    cls._read_vector(component_raw.get("end"), "arrivée du lien"),
                    bidirectional=bidirectional,
                    cost=cls._number(component_raw.get("cost", 1.0), "coût du lien"),
                    link_id=component_raw.get("link_id", ""),
                )
            elif component_type == "PlayerControllerComponent" and version >= 5:
                component = PlayerControllerComponent(
                    walk_speed=cls._number(component_raw.get("walk_speed", 4.5), "vitesse de marche"),
                    sprint_multiplier=cls._number(component_raw.get("sprint_multiplier", 1.65), "multiplicateur sprint"),
                    jump_speed=cls._number(component_raw.get("jump_speed", 5.0), "vitesse de saut"),
                    eye_height=cls._number(component_raw.get("eye_height", 0.68), "hauteur des yeux"),
                    mouse_sensitivity=cls._number(component_raw.get("mouse_sensitivity", 0.0025), "sensibilité souris"),
                    field_of_view=cls._number(component_raw.get("field_of_view", 75.0), "champ de vision"),
                    interaction_distance=cls._number(component_raw.get("interaction_distance", 2.8), "distance interaction"),
                )
            elif component_type == "HealthComponent" and version >= 6:
                component = HealthComponent(
                    maximum=cls._number(component_raw.get("maximum", 100.0), "vie maximale"),
                    current=cls._number(component_raw.get("current", 100.0), "vie"),
                )
            elif component_type == "MonsterAIComponent" and version >= 6:
                patrol = component_raw.get("patrol_points", [])
                if not isinstance(patrol, list):
                    raise ValueError("Les points de patrouille doivent être une liste.")
                component = MonsterAIComponent(
                    walk_speed=cls._number(component_raw.get("walk_speed", 2.0), "vitesse patrouille"),
                    chase_speed=cls._number(component_raw.get("chase_speed", 4.0), "vitesse poursuite"),
                    sight_range=cls._number(component_raw.get("sight_range", 14.0), "portée vue"),
                    field_of_view=cls._number(component_raw.get("field_of_view", 105.0), "champ vision"),
                    hearing_range=cls._number(component_raw.get("hearing_range", 10.0), "portée auditive"),
                    hearing_occlusion=cls._number(component_raw.get("hearing_occlusion", 0.22), "atténuation auditive"),
                    attack_range=cls._number(component_raw.get("attack_range", 1.6), "portée attaque"),
                    attack_damage=cls._number(component_raw.get("attack_damage", 15.0), "dégâts"),
                    attack_cooldown=cls._number(component_raw.get("attack_cooldown", 1.2), "délai attaque"),
                    search_duration=cls._number(component_raw.get("search_duration", 5.0), "durée recherche"),
                    patrol_points=[cls._read_vector(p, "point patrouille") for p in patrol],
                )
            elif component_type == "InventoryComponent" and version >= 7:
                items = component_raw.get("items", {})
                if not isinstance(items, dict) or len(items) > 256:
                    raise ValueError("Inventaire JSON invalide.")
                inventory = InventoryComponent(component_raw.get("max_slots", 12), component_raw.get("stack_limit", 99))
                for item_id, quantity in items.items():
                    if inventory.add_item(item_id, quantity) != quantity:
                        raise ValueError("Pile d'inventaire invalide ou trop grande.")
                component = inventory
            elif component_type == "ItemPickupComponent" and version >= 7:
                name = component_raw.get("display_name")
                if name is not None and not isinstance(name, str):
                    raise ValueError("Le nom de l'objet doit être une chaîne.")
                component = ItemPickupComponent(component_raw.get("item_id", ""), name, component_raw.get("quantity", 1))
            elif component_type == "LockedDoorComponent" and version >= 7:
                for flag in ("consume_key", "locked"):
                    if not isinstance(component_raw.get(flag, flag == "locked"), bool):
                        raise ValueError(f"{flag} doit être booléen.")
                component = LockedDoorComponent(
                    component_raw.get("required_item_id", ""),
                    consume_key=component_raw.get("consume_key", False),
                    locked=component_raw.get("locked", True),
                    locked_message=component_raw.get("locked_message", "La porte est verrouillée."),
                    unlocked_message=component_raw.get("unlocked_message", "La serrure s'ouvre."),
                )
            elif component_type == "InteractableComponent" and version >= 5:
                opened = component_raw.get("is_open", False)
                if not isinstance(opened, bool):
                    raise ValueError("is_open doit être booléen.")
                prompt = component_raw.get("prompt", "Interagir")
                if not isinstance(prompt, str):
                    raise ValueError("Le texte d'interaction doit être une chaîne.")
                component = InteractableComponent(
                    prompt=prompt,
                    max_distance=cls._number(component_raw.get("max_distance", 2.8), "distance interaction"),
                    action=component_raw.get("action", "toggle_door"),
                    open_angle_degrees=cls._number(component_raw.get("open_angle_degrees", 90.0), "angle porte"),
                )
                component.is_open = opened
            else:
                raise ValueError(f"Type de composant non pris en charge : {component_type!r}")
            component.enabled = enabled
            obj.add_component(component)

        children = raw.get("children", [])
        if not isinstance(children, list):
            raise ValueError("Les enfants doivent être une liste.")
        for child_data in children:
            obj.add_child(cls._read_object(child_data, counter, depth + 1, version))
        return obj

    @classmethod
    def from_dict(cls, data: Any) -> Scene:
        root = cls._require_mapping(data, "racine")
        if root.get("format") != _FORMAT:
            raise ValueError("Ce fichier n'est pas un fichier de scène HORROR ENGINE.")
        version = root.get("version")
        if not isinstance(version, int) or isinstance(version, bool) or version not in (1, 2, 3, 4, 5, 6, 7, 8, 9, _VERSION):
            raise ValueError(f"Version de scène non prise en charge : {version!r}")
        scene_data = cls._require_mapping(root.get("scene"), "scene")
        scene_id, name = scene_data.get("id"), scene_data.get("name")
        if not isinstance(scene_id, str) or not scene_id.strip():
            raise ValueError("Identifiant de scène invalide.")
        if not isinstance(name, str) or not name.strip():
            raise ValueError("Nom de scène invalide.")
        objects = scene_data.get("objects")
        if not isinstance(objects, list):
            raise ValueError("Les objets de scène doivent être une liste.")
        if len(objects) > _MAX_OBJECTS:
            raise ValueError("La scène dépasse la limite de 10 000 objets.")
        scene = Scene(name, scene_id)
        counter = [0]
        for object_data in objects:
            scene.add_object(cls._read_object(object_data, counter, version=version))
        return scene

    @classmethod
    def save(cls, scene: Scene, path: str | os.PathLike[str]) -> Path:
        """Écrit un JSON UTF-8 par remplacement atomique pour éviter les fichiers tronqués."""
        destination = Path(path).expanduser()
        if not str(destination).strip() or destination.name in ("", ".", ".."):
            raise ValueError("Chemin de sauvegarde invalide.")
        payload = json.dumps(cls.to_dict(scene), ensure_ascii=False, indent=2, allow_nan=False)
        encoded = payload.encode("utf-8")
        if len(encoded) > _MAX_FILE_BYTES:
            raise ValueError("Le fichier de scène dépasse la limite de 50 Mio.")
        destination.parent.mkdir(parents=True, exist_ok=True)
        temporary_name = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="wb", prefix=f".{destination.name}.", suffix=".tmp",
                dir=destination.parent, delete=False,
            ) as temporary:
                temporary_name = temporary.name
                temporary.write(encoded)
                temporary.flush()
                os.fsync(temporary.fileno())
            os.replace(temporary_name, destination)
        except Exception:
            if temporary_name and os.path.exists(temporary_name):
                os.unlink(temporary_name)
            raise
        return destination

    @classmethod
    def load(cls, path: str | os.PathLike[str]) -> Scene:
        """Charge une scène en mémoire puis la valide entièrement avant de la retourner."""
        source = Path(path).expanduser()
        if not source.is_file():
            raise FileNotFoundError(f"Fichier de scène introuvable : {source}")
        size = source.stat().st_size
        if size > _MAX_FILE_BYTES:
            raise ValueError("Le fichier de scène dépasse la limite de 50 Mio.")
        try:
            with source.open("rb") as file:
                raw = file.read(_MAX_FILE_BYTES + 1)
            if len(raw) > _MAX_FILE_BYTES:
                raise ValueError("Le fichier de scène dépasse la limite de 50 Mio.")
            data = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            raise ValueError(f"Fichier de scène JSON invalide : {error}") from error
        return cls.from_dict(data)
