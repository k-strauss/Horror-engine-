"""Analyse statique des dépendances entre assets et détection des références cassées/cycles."""
from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import PurePosixPath
from uuid import UUID

from .database import AssetDatabase, AssetRecord


_PATH_KEYS = {
    "texture_path", "sound_path", "mesh_path", "asset_path",
    "font_path", "environment_path", "material_path",
}
_GUID_KEYS = {"asset_guid", "texture_guid", "audio_guid", "mesh_guid", "font_guid", "sound_guid"}


@dataclass(frozen=True, slots=True)
class DependencyIssue:
    source_guid: str
    field: str
    reference: str
    reason: str


@dataclass(frozen=True, slots=True)
class DependencyReport:
    edges: tuple[tuple[str, str], ...]
    missing: tuple[DependencyIssue, ...]
    cycles: tuple[tuple[str, ...], ...]

    @property
    def is_valid(self) -> bool:
        return not self.missing and not self.cycles


class AssetDependencyGraph:
    """Construit un graphe GUID→GUID depuis les manifests/scènes JSON indexés."""

    def __init__(self, database: AssetDatabase) -> None:
        self.database = database

    def analyze(self) -> DependencyReport:
        by_path = {record.path: record for record in self.database.records}
        by_guid = {record.guid: record for record in self.database.records}
        edges: set[tuple[str, str]] = set()
        missing: list[DependencyIssue] = []

        def walk(source: AssetRecord, value: object, key: str = "") -> None:
            if isinstance(value, dict):
                for child_key, child_value in value.items():
                    walk(source, child_value, str(child_key).lower())
            elif isinstance(value, list):
                for child in value:
                    walk(source, child, key)
            elif isinstance(value, str) and key in _GUID_KEYS | _PATH_KEYS and value:
                target: AssetRecord | None = None
                if key in _GUID_KEYS or key.endswith("_guid"):
                    try:
                        target = by_guid.get(str(UUID(value)))
                    except ValueError:
                        target = None
                else:
                    normalized = PurePosixPath(value.replace("\\", "/")).as_posix()
                    candidates = (normalized, f"Assets/{normalized}")
                    target = next((by_path[item] for item in candidates if item in by_path), None)
                if target is None:
                    missing.append(DependencyIssue(source.guid, key, value, "référence introuvable"))
                elif target.guid != source.guid:
                    edges.add((source.guid, target.guid))

        for record in self.database.records:
            if record.kind not in ("data", "scene", "unknown") or not record.path.lower().endswith((".json", ".scene")):
                continue
            path = self.database.resolve(record.guid)
            try:
                payload = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, UnicodeError, json.JSONDecodeError):
                continue
            walk(record, payload)

        adjacency: dict[str, list[str]] = {guid: [] for guid in by_guid}
        for source, target in edges:
            adjacency.setdefault(source, []).append(target)
        # DFS itératif : un projet contenant une longue chaîne d'assets ne doit
        # pas dépendre de la limite de récursion Python.
        cycles: set[tuple[str, ...]] = set()
        visited: set[str] = set()
        for start_node in sorted(adjacency):
            if start_node in visited:
                continue
            path: list[str] = [start_node]
            active_index: dict[str, int] = {start_node: 0}
            stack: list[tuple[str, object]] = [
                (start_node, iter(sorted(adjacency.get(start_node, ()))))
            ]
            while stack:
                node, children = stack[-1]
                try:
                    child = next(children)
                except StopIteration:
                    stack.pop()
                    visited.add(node)
                    active_index.pop(node, None)
                    path.pop()
                    continue
                if child in active_index:
                    cycle = tuple(path[active_index[child]:] + [child])
                    # Canonicalise la rotation afin d'éviter les doublons.
                    ring = cycle[:-1]
                    if ring:
                        rotations = [tuple(ring[index:] + ring[:index]) for index in range(len(ring))]
                        canonical = min(rotations)
                        cycles.add(canonical + (canonical[0],))
                elif child not in visited:
                    active_index[child] = len(path)
                    path.append(child)
                    stack.append((child, iter(sorted(adjacency.get(child, ())))))
        return DependencyReport(
            tuple(sorted(edges)),
            tuple(sorted(missing, key=lambda item: (item.source_guid, item.field, item.reference))),
            tuple(sorted(cycles)),
        )
