"""Base d'assets locale : GUID stables, empreintes et chemins confinés au projet.

Le format est volontairement indépendant du renderer : l'import et l'indexation
peuvent être exécutés sans contexte OpenGL.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import tempfile
from typing import Iterable
from uuid import UUID, uuid4


_DATABASE_FORMAT = "horror_engine_asset_database"
_DATABASE_VERSION = 1
_DATABASE_NAME = ".horror_assets.json"
_IGNORED_DIRECTORIES = {".git", ".venv", "__pycache__", "Builds", "build", "dist"}
_KIND_BY_SUFFIX = {
    ".png": "texture", ".jpg": "texture", ".jpeg": "texture", ".tga": "texture",
    ".bmp": "texture", ".webp": "texture", ".hdr": "environment", ".exr": "environment",
    ".obj": "mesh", ".fbx": "mesh", ".gltf": "mesh", ".glb": "mesh",
    ".wav": "audio", ".ogg": "audio", ".mp3": "audio", ".flac": "audio",
    ".ttf": "font", ".otf": "font",
    ".vert": "shader", ".frag": "shader", ".glsl": "shader",
    ".json": "data", ".scene": "scene",
}


@dataclass(frozen=True, slots=True)
class AssetRecord:
    """Métadonnées vérifiables d'une ressource du projet."""

    guid: str
    path: str
    kind: str
    size_bytes: int
    sha256: str
    mtime_ns: int


class AssetDatabase:
    """Indexe les fichiers de Assets sans importer de dépendance graphique."""

    def __init__(self, project_root: str | Path, assets_directory: str = "Assets") -> None:
        self.root = Path(project_root).expanduser().resolve()
        if not self.root.is_dir():
            raise NotADirectoryError(f"Racine de projet introuvable : {self.root}")
        candidate = self._safe_path(assets_directory)
        self.assets_root = candidate
        self.assets_root.mkdir(parents=True, exist_ok=True)
        self.database_path = self.root / _DATABASE_NAME
        self._records: dict[str, AssetRecord] = {}
        self._by_path: dict[str, AssetRecord] = {}
        self._load()

    @staticmethod
    def _is_inside(path: Path, parent: Path) -> bool:
        try:
            path.relative_to(parent)
            return True
        except ValueError:
            return False

    def _safe_path(self, relative_path: str | Path) -> Path:
        raw = str(relative_path)
        if not raw or "\x00" in raw:
            raise ValueError("Chemin de ressource vide ou invalide.")
        candidate = (self.root / raw).resolve()
        if not self._is_inside(candidate, self.root):
            raise ValueError(f"Le chemin sort du projet : {raw}")
        return candidate

    def _load(self) -> None:
        if not self.database_path.exists():
            return
        try:
            payload = json.loads(self.database_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError) as error:
            raise ValueError(f"Base d'assets illisible : {error}") from error
        if not isinstance(payload, dict) or payload.get("format") != _DATABASE_FORMAT:
            raise ValueError("Format de base d'assets invalide.")
        if payload.get("version") != _DATABASE_VERSION:
            raise ValueError("Version de base d'assets non prise en charge.")
        entries = payload.get("assets")
        if not isinstance(entries, list):
            raise ValueError("La liste des assets est invalide.")
        for item in entries:
            if not isinstance(item, dict):
                raise ValueError("Entrée d'asset invalide.")
            try:
                record = AssetRecord(**item)
                if str(UUID(record.guid)) != record.guid:
                    raise ValueError("GUID non canonique.")
                if not isinstance(record.path, str):
                    raise ValueError("Chemin d'asset invalide.")
                relative = PurePosixPath(record.path)
                if (not record.path or relative.as_posix() != record.path or relative.is_absolute()
                        or any(part in ("", ".", "..") for part in relative.parts)
                        or "\\" in record.path):
                    raise ValueError("Chemin d'asset non canonique.")
                resolved = self._safe_path(record.path)
                if not self._is_inside(resolved, self.assets_root):
                    raise ValueError("Asset enregistré hors du dossier Assets.")
                if (not isinstance(record.kind, str) or not record.kind
                        or type(record.size_bytes) is not int or record.size_bytes < 0
                        or type(record.mtime_ns) is not int or record.mtime_ns < 0
                        or not isinstance(record.sha256, str)
                        or len(record.sha256) != 64
                        or any(char not in "0123456789abcdef" for char in record.sha256)):
                    raise ValueError("Métadonnées d'asset hors limites.")
            except (TypeError, ValueError, AttributeError) as error:
                raise ValueError("Métadonnées d'asset invalides.") from error
            if record.guid in self._records or record.path in self._by_path:
                raise ValueError("GUID ou chemin dupliqué dans la base d'assets.")
            self._records[record.guid] = record
            self._by_path[record.path] = record

    @staticmethod
    def _hash_file(path: Path) -> str:
        digest = hashlib.sha256()
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
        return digest.hexdigest()

    def scan(self) -> tuple[AssetRecord, ...]:
        """Indexe les fichiers et conserve les GUID lors des déplacements non ambigus.

        La correspondance exacte par chemin reste prioritaire. Pour un asset déplacé,
        une empreinte (taille + SHA-256) unique dans l'ancien et le nouvel index
        permet de conserver son GUID. Les contenus dupliqués restent volontairement
        ambigus : aucun GUID n'est transféré arbitrairement.
        """
        previous = dict(self._by_path)
        discovered_files: list[tuple[Path, str, int, str]] = []
        if not self.assets_root.exists():
            self.assets_root.mkdir(parents=True)
        for directory, dirnames, filenames in os.walk(self.assets_root, followlinks=False):
            base = Path(directory)
            dirnames[:] = sorted(
                name for name in dirnames
                if name not in _IGNORED_DIRECTORIES and not name.startswith(".")
                and not (base / name).is_symlink()
            )
            for filename in sorted(filenames):
                path = base / filename
                if path.is_symlink() or not path.is_file():
                    continue
                resolved = path.resolve()
                if not self._is_inside(resolved, self.assets_root):
                    continue
                relative = path.relative_to(self.root).as_posix()
                if relative == _DATABASE_NAME:
                    continue
                stat = path.stat()
                discovered_files.append((
                    path, relative, stat.st_size, self._hash_file(path)
                ))

        discovered_paths = {relative for _, relative, _, _ in discovered_files}
        old_by_signature: dict[tuple[int, str], list[AssetRecord]] = {}
        for record in previous.values():
            # Un GUID déjà conservé à son chemin ne peut pas être réattribué.
            if record.path not in discovered_paths:
                old_by_signature.setdefault((record.size_bytes, record.sha256), []).append(record)
        new_by_signature: dict[tuple[int, str], list[int]] = {}
        for index, (_, relative, size, digest) in enumerate(discovered_files):
            if relative not in previous:
                new_by_signature.setdefault((size, digest), []).append(index)

        moved_guids: dict[int, str] = {}
        for signature, indices in new_by_signature.items():
            old_records = old_by_signature.get(signature, [])
            if len(indices) == 1 and len(old_records) == 1:
                moved_guids[indices[0]] = old_records[0].guid

        discovered: list[AssetRecord] = []
        for index, (path, relative, size, digest) in enumerate(discovered_files):
            old = previous.get(relative)
            guid = old.guid if old else moved_guids.get(index, str(uuid4()))
            discovered.append(AssetRecord(
                guid=guid,
                path=relative,
                kind=_KIND_BY_SUFFIX.get(path.suffix.lower(), "unknown"),
                size_bytes=size,
                sha256=digest,
                mtime_ns=path.stat().st_mtime_ns,
            ))
        self._records = {record.guid: record for record in discovered}
        self._by_path = {record.path: record for record in discovered}
        self._save()
        return tuple(sorted(discovered, key=lambda record: record.path.casefold()))

    def _save(self) -> None:
        payload = {
            "format": _DATABASE_FORMAT,
            "version": _DATABASE_VERSION,
            "assets": [asdict(item) for item in sorted(self._records.values(), key=lambda item: item.path)],
        }
        self._atomic_write(self.database_path, json.dumps(payload, ensure_ascii=False, indent=2) + "\n")

    @staticmethod
    def _atomic_write(path: Path, content: str) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary: str | None = None
        try:
            with tempfile.NamedTemporaryFile(
                "w", encoding="utf-8", newline="\n", dir=path.parent,
                prefix=f".{path.name}.", suffix=".tmp", delete=False,
            ) as stream:
                temporary = stream.name
                stream.write(content)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, path)
        finally:
            if temporary and os.path.exists(temporary):
                os.unlink(temporary)

    def get(self, guid: str) -> AssetRecord | None:
        return self._records.get(str(guid))

    def find(self, relative_path: str) -> AssetRecord | None:
        normalized = PurePosixPath(relative_path).as_posix()
        return self._by_path.get(normalized)

    def resolve(self, guid: str, *, must_exist: bool = True) -> Path:
        record = self.get(guid)
        if record is None:
            raise KeyError(f"GUID d'asset inconnu : {guid}")
        path = self._safe_path(record.path)
        if must_exist and not path.is_file():
            raise FileNotFoundError(f"Asset manquant : {record.path}")
        return path

    def import_file(self, source: str | Path, destination: str | Path) -> AssetRecord:
        """Copie une ressource dans Assets et renvoie ses métadonnées indexées."""
        source_path = Path(source).expanduser().resolve()
        if not source_path.is_file():
            raise FileNotFoundError(f"Fichier source introuvable : {source_path}")
        relative = PurePosixPath(str(destination).replace("\\", "/"))
        if relative.is_absolute() or any(part in ("", ".", "..") for part in relative.parts):
            raise ValueError("La destination doit être un chemin relatif sûr dans Assets.")
        target = self._safe_path(self.assets_root.relative_to(self.root) / Path(*relative.parts))
        if not self._is_inside(target, self.assets_root):
            raise ValueError("La destination sort du dossier Assets.")
        if target.exists():
            raise FileExistsError(f"Un asset existe déjà à cet emplacement : {target}")
        target.parent.mkdir(parents=True, exist_ok=True)
        temporary = target.with_name(f".{target.name}.importing")
        try:
            shutil.copy2(source_path, temporary)
            os.replace(temporary, target)
        finally:
            if temporary.exists():
                temporary.unlink()
        self.scan()
        record = self.find(target.relative_to(self.root).as_posix())
        if record is None:
            raise RuntimeError("L'asset copié n'a pas été indexé.")
        return record

    @property
    def records(self) -> tuple[AssetRecord, ...]:
        return tuple(sorted(self._records.values(), key=lambda record: record.path.casefold()))
