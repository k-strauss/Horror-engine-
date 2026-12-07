"""Création, validation et ouverture de projets HORROR ENGINE."""
from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
import json
import os
from pathlib import Path
import tempfile
from typing import Any
from uuid import UUID, uuid4


_PROJECT_FORMAT = "horror_engine_project"
_PROJECT_VERSION = 2
_MANIFEST_NAME = "project.horror"


@dataclass(slots=True)
class EngineProject:
    """Projet ouvert et chemins canoniques de ses dossiers."""

    root: Path
    name: str
    version: int = _PROJECT_VERSION
    default_scene: str = "Scenes/Main.scene.json"
    settings: dict[str, Any] = field(default_factory=dict)
    project_id: str = field(default_factory=lambda: str(uuid4()))

    @property
    def assets_directory(self) -> Path:
        return self.root / "Assets"

    @property
    def scenes_directory(self) -> Path:
        return self.root / "Scenes"

    @property
    def builds_directory(self) -> Path:
        return self.root / "Builds"

    @property
    def manifest_path(self) -> Path:
        return self.root / _MANIFEST_NAME

    def resolve(self, relative_path: str | Path) -> Path:
        raw = str(relative_path)
        if not raw or "\x00" in raw:
            raise ValueError("Chemin de projet vide ou invalide.")
        candidate = (self.root / raw).resolve()
        try:
            candidate.relative_to(self.root.resolve())
        except ValueError as error:
            raise ValueError(f"Le chemin sort du projet : {raw}") from error
        return candidate

    def to_dict(self) -> dict[str, Any]:
        return {
            "format": _PROJECT_FORMAT,
            "version": self.version,
            "name": self.name,
            "project_id": self.project_id,
            "default_scene": self.default_scene,
            "settings": self.settings,
        }

    def save(self) -> Path:
        ProjectManager._write_json(self.manifest_path, self.to_dict())
        return self.manifest_path


class ProjectManager:
    """API sans dépendance graphique pour gérer le cycle de vie des projets."""

    @staticmethod
    def _write_json(path: Path, payload: dict[str, Any]) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary: str | None = None
        try:
            with tempfile.NamedTemporaryFile(
                "w", encoding="utf-8", newline="\n", dir=path.parent,
                prefix=f".{path.name}.", suffix=".tmp", delete=False,
            ) as stream:
                temporary = stream.name
                json.dump(payload, stream, ensure_ascii=False, indent=2, allow_nan=False)
                stream.write("\n")
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, path)
        finally:
            if temporary and os.path.exists(temporary):
                os.unlink(temporary)

    @staticmethod
    def _write_backup(path: Path, content: bytes) -> Path:
        """Conserve exactement le manifeste historique avant une migration."""
        digest = hashlib.sha256(content).hexdigest()[:12]
        backup = path.with_name(f"{path.name}.v1-{digest}.bak")
        if backup.exists():
            if backup.read_bytes() != content:
                raise FileExistsError(f"La sauvegarde de migration existe déjà : {backup}")
            return backup
        temporary: str | None = None
        try:
            with tempfile.NamedTemporaryFile(
                "wb", dir=path.parent, prefix=f".{backup.name}.",
                suffix=".tmp", delete=False,
            ) as stream:
                temporary = stream.name
                stream.write(content)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, backup)
        finally:
            if temporary and os.path.exists(temporary):
                os.unlink(temporary)
        return backup

    @staticmethod
    def _validate_name(name: str) -> str:
        if not isinstance(name, str) or not name.strip():
            raise ValueError("Le nom du projet ne peut pas être vide.")
        clean = name.strip()
        if clean in {".", ".."} or any(char in clean for char in ("/", "\\", "\x00")):
            raise ValueError("Le nom du projet ne peut pas contenir de séparateur.")
        return clean

    @classmethod
    def create(cls, location: str | Path, name: str) -> EngineProject:
        clean_name = cls._validate_name(name)
        parent = Path(location).expanduser().resolve()
        parent.mkdir(parents=True, exist_ok=True)
        root = (parent / clean_name).resolve()
        if root.exists() and any(root.iterdir()):
            raise FileExistsError(f"Le dossier de projet n'est pas vide : {root}")
        root.mkdir(parents=True, exist_ok=True)
        project = EngineProject(root=root, name=clean_name)
        for directory in (project.assets_directory, project.scenes_directory, project.builds_directory):
            directory.mkdir(parents=True, exist_ok=True)
        project.save()
        return project

    @classmethod
    def open(cls, manifest_or_directory: str | Path) -> EngineProject:
        supplied = Path(manifest_or_directory).expanduser().resolve()
        manifest = supplied / _MANIFEST_NAME if supplied.is_dir() else supplied
        if manifest.name != _MANIFEST_NAME:
            raise ValueError(f"Le fichier projet doit s'appeler {_MANIFEST_NAME}.")
        if not manifest.is_file():
            raise FileNotFoundError(f"Projet introuvable : {manifest}")
        try:
            original_bytes = manifest.read_bytes()
            payload = json.loads(original_bytes.decode("utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError) as error:
            raise ValueError(f"Manifest de projet illisible : {error}") from error
        if not isinstance(payload, dict) or payload.get("format") != _PROJECT_FORMAT:
            raise ValueError("Format de projet HORROR ENGINE invalide.")

        version = payload.get("version")
        if type(version) is not int:
            raise ValueError(f"Version de projet non prise en charge : {version!r}")
        migrated_from_v1 = version == 1
        if migrated_from_v1:
            migrated = dict(payload)
            migrated["version"] = _PROJECT_VERSION
            migrated["project_id"] = str(uuid4())
            cls._write_backup(manifest, original_bytes)
            payload = migrated
            version = _PROJECT_VERSION
        elif version != _PROJECT_VERSION:
            raise ValueError(f"Version de projet non prise en charge : {version!r}")

        name = cls._validate_name(payload.get("name"))
        default_scene = payload.get("default_scene")
        if not isinstance(default_scene, str) or not default_scene.strip():
            raise ValueError("La scène par défaut est invalide.")
        settings = payload.get("settings", {})
        if not isinstance(settings, dict):
            raise ValueError("Les paramètres du projet doivent être un objet JSON.")
        project_id = payload.get("project_id")
        if not isinstance(project_id, str):
            raise ValueError("L'identifiant du projet est invalide.")
        try:
            project_id = str(UUID(project_id))
        except (ValueError, AttributeError) as error:
            raise ValueError("L'identifiant du projet est invalide.") from error

        root = manifest.parent.resolve()
        project = EngineProject(root, name, version, default_scene, settings, project_id)
        project.resolve(default_scene)
        for directory in (project.assets_directory, project.scenes_directory, project.builds_directory):
            directory.mkdir(parents=True, exist_ok=True)
        if migrated_from_v1:
            project.save()
        return project
