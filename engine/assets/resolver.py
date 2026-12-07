"""Résolution des GUID de maillages et cache mémoire des imports.

Le cache est indexé par GUID et SHA-256 : toute modification d'un fichier source
produit une nouvelle entrée, sans invalider les données d'une scène déjà chargée.
"""
from __future__ import annotations

from collections import OrderedDict
from dataclasses import dataclass
from pathlib import Path

from engine.scene.audio import AudioSourceComponent


@dataclass(frozen=True, slots=True)
class AssetResolutionReport:
    resolved: int
    unresolved: tuple[str, ...]


class AssetResolver:
    """Recharge les maillages de scène depuis la base d'assets du projet."""

    def __init__(self, database, max_cached_models: int = 32) -> None:
        from engine.assets.database import AssetDatabase
        if not isinstance(database, AssetDatabase):
            raise TypeError("AssetResolver attend une AssetDatabase.")
        if isinstance(max_cached_models, bool) or not isinstance(max_cached_models, int) or max_cached_models < 1:
            raise ValueError("max_cached_models doit être un entier positif.")
        self.database = database
        self.max_cached_models = max_cached_models
        self._cache: OrderedDict[tuple[str, str], dict[tuple[int, int], object]] = OrderedDict()

    def _load_model(self, guid: str):
        from engine.assets.gltf import GltfImporter
        record = self.database.get(guid)
        if record is None:
            raise KeyError(f"GUID d'asset absent de l'index : {guid}")
        if Path(record.path).suffix.lower() not in (".gltf", ".glb"):
            raise ValueError(f"Le GUID {guid} ne référence pas un modèle glTF/GLB.")
        key = (guid, record.sha256)
        cached = self._cache.get(key)
        if cached is not None:
            self._cache.move_to_end(key)
            return cached
        path = self.database.resolve(guid)
        primitives = GltfImporter.load(path)
        indexed = {
            (item.source_mesh_index, item.primitive_index): item
            for item in primitives
        }
        if not indexed:
            raise ValueError(f"Aucune primitive importable dans {record.path}.")
        self._cache[key] = indexed
        self._cache.move_to_end(key)
        while len(self._cache) > self.max_cached_models:
            self._cache.popitem(last=False)
        return indexed

    def resolve_scene(self, scene) -> AssetResolutionReport:
        """Réhydrate les MeshComponent guidés et conserve leurs matériaux édités."""
        from engine.geometry import MeshComponent
        resolved = 0
        unresolved: list[str] = []
        for obj in scene.iter_objects():
            for component in obj.components:
                if isinstance(component, MeshComponent) and component.asset_guid is not None:
                    try:
                        primitives = self._load_model(component.asset_guid)
                        if component.source_mesh_index is None:
                            if len(primitives) != 1:
                                raise ValueError("Référence sans index ambiguë : le modèle contient plusieurs primitives.")
                            primitive = next(iter(primitives.values()))
                        else:
                            key = (component.source_mesh_index, component.primitive_index)
                            primitive = primitives.get(key)
                            if primitive is None:
                                raise KeyError(f"Primitive source introuvable : {key}")
                        component.mesh = primitive.mesh
                        resolved += 1
                    except (OSError, KeyError, TypeError, ValueError) as error:
                        unresolved.append(f"{obj.name} (maillage): {error}")
                material = getattr(component, "material", None)
                texture_guid = getattr(material, "texture_guid", None)
                if texture_guid is not None:
                    try:
                        record = self.database.get(texture_guid)
                        if record is None or record.kind != "texture":
                            raise KeyError(f"GUID texture introuvable ou de type incorrect : {texture_guid}")
                        if Path(record.path).suffix.lower() not in (".png", ".jpg", ".jpeg", ".tga", ".bmp", ".webp"):
                            raise ValueError(f"Format de texture non pris en charge : {record.path}")
                        material.texture_path = record.path
                        resolved += 1
                    except (OSError, KeyError, TypeError, ValueError) as error:
                        unresolved.append(f"{obj.name} (texture): {error}")
                sound_guid = getattr(component, "sound_guid", None)
                if sound_guid is not None:
                    try:
                        record = self.database.get(sound_guid)
                        if record is None or record.kind != "audio":
                            raise KeyError(f"GUID audio introuvable ou de type incorrect : {sound_guid}")
                        if Path(record.path).suffix.lower() not in (".wav", ".ogg", ".mp3", ".flac"):
                            raise ValueError(f"Format audio non pris en charge : {record.path}")
                        if isinstance(component, AudioSourceComponent):
                            component.sound_path = record.path
                        resolved += 1
                    except (OSError, KeyError, TypeError, ValueError) as error:
                        unresolved.append(f"{obj.name} (audio): {error}")
        return AssetResolutionReport(resolved, tuple(unresolved))

    def invalidate(self, guid: str | None = None) -> None:
        """Purge un modèle du cache, ou vide le cache complet."""
        if guid is None:
            self._cache.clear()
            return
        for key in tuple(self._cache):
            if key[0] == guid:
                del self._cache[key]

    @property
    def cached_model_count(self) -> int:
        return len(self._cache)
