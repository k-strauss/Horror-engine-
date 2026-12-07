"""Sauvegardes de parties versionnées et isolées par identifiant de projet."""
from __future__ import annotations

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import tempfile
from typing import Any

from engine.project import EngineProject
from engine.scene import Scene

_SAVE_FORMAT = "horror_engine_save"
_SAVE_VERSION = 1
_SLOT_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,47}$")
_MAX_SAVE_BYTES = 50 * 1024 * 1024


class SaveGameStore:
    """Stocke des snapshots de scène sous Builds/Saves sans modifier la scène source."""

    def __init__(self, project: EngineProject) -> None:
        self.project = project
        self.directory = project.resolve("Saves")
        self.directory.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def _slot_path(slot: str) -> str:
        if not isinstance(slot, str) or not _SLOT_PATTERN.fullmatch(slot):
            raise ValueError("Nom de sauvegarde invalide (1 à 48 caractères alphanumériques, _ ou -).")
        return f"{slot}.save.json"

    def save(self, slot: str, scene: Scene) -> Path:
        from engine.scene.serialization import SceneSerializer

        destination = self.project.resolve(Path("Saves") / self._slot_path(slot))
        payload: dict[str, Any] = {
            "format": _SAVE_FORMAT,
            "version": _SAVE_VERSION,
            "project_id": self.project.project_id,
            "saved_at": datetime.now(timezone.utc).isoformat(),
            "scene": SceneSerializer.to_dict(scene),
        }
        encoded = json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False).encode("utf-8")
        if len(encoded) > _MAX_SAVE_BYTES:
            raise ValueError("La sauvegarde dépasse la limite de 50 Mio.")
        temporary: str | None = None
        try:
            with tempfile.NamedTemporaryFile(
                "wb", dir=destination.parent, prefix=f".{destination.name}.",
                suffix=".tmp", delete=False,
            ) as stream:
                temporary = stream.name
                stream.write(encoded)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, destination)
        finally:
            if temporary and os.path.exists(temporary):
                os.unlink(temporary)
        return destination

    def load(self, slot: str) -> Scene:
        from engine.scene.serialization import SceneSerializer

        source = self.project.resolve(Path("Saves") / self._slot_path(slot))
        if not source.is_file():
            raise FileNotFoundError(f"Sauvegarde introuvable : {slot}")
        if source.stat().st_size > _MAX_SAVE_BYTES:
            raise ValueError("La sauvegarde dépasse la limite de 50 Mio.")
        try:
            payload = json.loads(source.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError) as error:
            raise ValueError(f"Sauvegarde illisible : {error}") from error
        if not isinstance(payload, dict) or payload.get("format") != _SAVE_FORMAT:
            raise ValueError("Format de sauvegarde invalide.")
        if type(payload.get("version")) is not int or payload["version"] != _SAVE_VERSION:
            raise ValueError("Version de sauvegarde non prise en charge.")
        if payload.get("project_id") != self.project.project_id:
            raise ValueError("Cette sauvegarde appartient à un autre projet.")
        if not isinstance(payload.get("saved_at"), str):
            raise ValueError("Horodatage de sauvegarde invalide.")
        return SceneSerializer.from_dict(payload.get("scene"))
