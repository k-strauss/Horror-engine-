"""Packaging reproductible et vérifiable des projets HORROR ENGINE.

Ce module produit un bundle de projet portable (scènes + assets + manifeste),
pas un exécutable autonome du runtime. Il refuse les liens symboliques et les
chemins sortant du projet afin d'éviter les archives ambiguës ou dangereuses.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import tempfile
import zipfile

from engine.project import EngineProject, ProjectManager

_FORMAT = "horror_engine_build"
_BUILD_VERSION = 1
_FIXED_TIME = (1980, 1, 1, 0, 0, 0)
_EXCLUDED_PARTS = {".git", ".venv", "__pycache__", ".pytest_cache", ".mypy_cache"}


@dataclass(frozen=True, slots=True)
class BuildReport:
    archive: Path
    files: int
    bytes_written: int
    sha256: str
    profile: str


class ProjectPackager:
    """Construit une archive ZIP stable à contenu identique."""

    PROFILES = ("development", "release")

    @staticmethod
    def _hash(path: Path) -> str:
        digest = hashlib.sha256()
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
        return digest.hexdigest()

    @staticmethod
    def _safe_relative(path: Path, root: Path) -> str:
        try:
            relative = path.relative_to(root)
        except ValueError as error:
            raise ValueError(f"Fichier hors du projet : {path}") from error
        value = PurePosixPath(*relative.parts).as_posix()
        if not value or value.startswith("/") or ".." in PurePosixPath(value).parts:
            raise ValueError(f"Chemin de build invalide : {value!r}")
        return value

    @classmethod
    def _collect(cls, project: EngineProject) -> list[tuple[str, Path]]:
        root = project.root.resolve()
        selected: list[tuple[str, Path]] = []
        seen_casefold: set[str] = set()
        for folder_name in ("Assets", "Scenes"):
            folder = getattr(project, "assets_directory" if folder_name == "Assets" else "scenes_directory")
            if not folder.exists():
                continue
            for current, dirs, files in os.walk(folder, followlinks=False):
                current_path = Path(current)
                kept_dirs = []
                for name in sorted(dirs):
                    candidate = current_path / name
                    if candidate.is_symlink():
                        raise ValueError(f"Les liens symboliques ne sont pas autorisés dans un build : {candidate}")
                    if name not in _EXCLUDED_PARTS:
                        kept_dirs.append(name)
                dirs[:] = kept_dirs
                for name in sorted(files):
                    path = current_path / name
                    if path.is_symlink() or not path.is_file():
                        raise ValueError(f"Les liens symboliques ne sont pas autorisés dans un build : {path}")
                    resolved = path.resolve()
                    relative = cls._safe_relative(resolved, root)
                    folded = relative.casefold()
                    if folded in seen_casefold:
                        raise ValueError(f"Collision de chemins insensible à la casse : {relative}")
                    seen_casefold.add(folded)
                    selected.append((relative, resolved))
        asset_index = root / ".horror_assets.json"
        if asset_index.exists():
            if asset_index.is_symlink() or not asset_index.is_file():
                raise ValueError("L'index d'assets est invalide ou symbolique.")
            selected.append((cls._safe_relative(asset_index.resolve(), root), asset_index.resolve()))
        manifest = project.manifest_path
        if not manifest.is_file() or manifest.is_symlink():
            raise FileNotFoundError("Le manifeste project.horror est absent ou invalide.")
        relative_manifest = cls._safe_relative(manifest.resolve(), root)
        selected.append((relative_manifest, manifest.resolve()))
        selected.sort(key=lambda item: item[0])
        return selected

    @classmethod
    def build(
        cls,
        project: EngineProject | str | Path,
        output: str | Path | None = None,
        profile: str = "release",
    ) -> BuildReport:
        if profile not in cls.PROFILES:
            raise ValueError(f"Profil inconnu : {profile}. Choix : {', '.join(cls.PROFILES)}")
        opened = project if isinstance(project, EngineProject) else ProjectManager.open(project)
        # Revalide le manifeste et la scène par défaut avant de créer l'archive.
        opened = ProjectManager.open(opened.manifest_path)
        scene_path = opened.resolve(opened.default_scene)
        if not scene_path.is_file():
            raise FileNotFoundError(f"Scène par défaut introuvable : {opened.default_scene}")
        try:
            from engine.scene import SceneSerializer
            SceneSerializer.load(scene_path)
        except Exception as error:
            raise ValueError(f"La scène par défaut ne peut pas être chargée : {error}") from error

        files = cls._collect(opened)
        entries = []
        total = 0
        for relative, path in files:
            size = path.stat().st_size
            total += size
            entries.append({"path": relative, "size": size, "sha256": cls._hash(path)})
        build_manifest = {
            "format": _FORMAT,
            "version": _BUILD_VERSION,
            "project": opened.name,
            "profile": profile,
            "default_scene": opened.default_scene,
            "files": entries,
        }
        payload = json.dumps(build_manifest, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
        destination = Path(output).expanduser().resolve() if output is not None else (
            opened.builds_directory / f"{opened.name}-{profile}.zip"
        ).resolve()
        destination.parent.mkdir(parents=True, exist_ok=True)
        try:
            destination.relative_to(opened.root.resolve())
            inside_project = True
        except ValueError:
            inside_project = False
        if inside_project and any(path == destination for _, path in files):
            raise ValueError("Le fichier de sortie ne peut pas remplacer une ressource du projet.")

        temporary: str | None = None
        try:
            with tempfile.NamedTemporaryFile(
                dir=destination.parent, prefix=f".{destination.name}.", suffix=".tmp", delete=False
            ) as stream:
                temporary = stream.name
            with zipfile.ZipFile(temporary, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
                for relative, path in files:
                    info = zipfile.ZipInfo(relative, _FIXED_TIME)
                    info.compress_type = zipfile.ZIP_DEFLATED
                    info.external_attr = 0o100644 << 16
                    archive.writestr(info, path.read_bytes())
                info = zipfile.ZipInfo("build_manifest.json", _FIXED_TIME)
                info.compress_type = zipfile.ZIP_DEFLATED
                info.external_attr = 0o100644 << 16
                archive.writestr(info, payload)
            os.replace(temporary, destination)
            temporary = None
        finally:
            if temporary and os.path.exists(temporary):
                os.unlink(temporary)
        return BuildReport(destination, len(files), total, cls._hash(destination), profile)
