"""Mesures reproductibles CPU/mémoire des fondations d'un projet HORROR ENGINE.

Ce benchmark n'ouvre aucun contexte graphique. Il mesure l'indexation des assets,
l'analyse du graphe et le chargement/sérialisation de la scène par défaut.
"""
from __future__ import annotations

import argparse
import json
import platform
import statistics
import sys
import time
import tracemalloc
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from engine.assets import AssetDatabase, AssetDependencyGraph
from engine.project import ProjectManager
from engine.scene.serialization import SceneSerializer


def measure(operation, iterations: int) -> dict[str, float]:
    samples: list[float] = []
    tracemalloc.start()
    try:
        for _ in range(iterations):
            started = time.perf_counter()
            operation()
            samples.append(time.perf_counter() - started)
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    return {
        "iterations": iterations,
        "mean_seconds": statistics.mean(samples),
        "median_seconds": statistics.median(samples),
        "min_seconds": min(samples),
        "max_seconds": max(samples),
        "peak_traced_bytes": peak,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path, help="Dossier contenant project.horror")
    parser.add_argument("--iterations", type=int, default=5)
    args = parser.parse_args()
    if isinstance(args.iterations, bool) or args.iterations < 1 or args.iterations > 100:
        parser.error("--iterations doit être compris entre 1 et 100")

    project = ProjectManager.open(args.project)
    database = AssetDatabase(project.root)
    database.scan()
    graph = AssetDependencyGraph(database)
    scene_path = project.resolve(project.default_scene)
    if not scene_path.is_file():
        parser.error(f"Scène par défaut introuvable : {scene_path}")

    scene = SceneSerializer.load(scene_path)
    report = graph.analyze()
    result = {
        "engine": "HORROR ENGINE",
        "project": project.name,
        "project_id": project.project_id,
        "environment": {
            "python": sys.version.split()[0],
            "implementation": platform.python_implementation(),
            "platform": platform.platform(),
            "processor": platform.processor(),
        },
        "assets": {
            "count": len(database.records),
            "dependency_edges": len(report.edges),
            "missing_references": len(report.missing),
            "cycles": len(report.cycles),
        },
        "scene": {
            "name": scene.name,
            "objects": sum(1 for _ in scene.iter_objects()),
        },
        "benchmarks": {
            "asset_scan": measure(database.scan, args.iterations),
            "dependency_graph": measure(graph.analyze, args.iterations),
            "scene_load": measure(lambda: SceneSerializer.load(scene_path), args.iterations),
            "scene_serialize": measure(lambda: SceneSerializer.to_dict(scene), args.iterations),
        },
        "notes": [
            "Mesures CPU et mémoire Python via tracemalloc ; elles ne représentent pas la mémoire native complète.",
            "Aucune mesure GPU/VRAM n'est effectuée par ce benchmark headless.",
            "Comparer les résultats sur la même machine, la même version du projet et le même nombre d'itérations.",
        ],
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
