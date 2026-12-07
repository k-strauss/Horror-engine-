"""Lanceur headless minimal de projets HORROR ENGINE."""

from __future__ import annotations

import argparse
import logging
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from engine.runtime import GameRuntime


def main() -> int:
    parser = argparse.ArgumentParser(description="Lance/valide un projet HORROR ENGINE sans éditeur.")
    parser.add_argument("project", type=Path, help="Dossier projet ou chemin project.horror")
    parser.add_argument("--validate", action="store_true", help="Charge la scène par défaut puis s'arrête.")
    parser.add_argument("--frames", type=int, default=None, help="Nombre de frames headless (test/smoke).")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s | %(message)s")
    try:
        runtime = GameRuntime(args.project)
        if args.validate:
            runtime.initialize()
            assert runtime.scene is not None
            print(f"Projet valide : {runtime.project.name} [{runtime.project.project_id}]")
            print(f"Scène chargée : {runtime.scene.name} ({sum(1 for _ in runtime.scene.iter_objects())} objets)")
            runtime.shutdown()
        else:
            stats = runtime.run(max_frames=args.frames)
            print(
                f"Runtime arrêté : {stats.frame_count} frames, "
                f"{stats.simulation_steps} pas de simulation, "
                f"{stats.elapsed_seconds:.3f}s simulées."
            )
        return 0
    except Exception as error:
        logging.exception("Échec du lancement du projet.")
        print(f"Erreur runtime : {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
