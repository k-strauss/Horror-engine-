"""Construit un bundle ZIP vérifié d'un projet HORROR ENGINE.

Exemple : python tools/package_project.py ./MonProjet --profile release
"""
from __future__ import annotations

import argparse
import json

from engine.build import ProjectPackager


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", help="Dossier du projet ou chemin vers project.horror")
    parser.add_argument("--output", help="Chemin de l'archive ZIP de sortie")
    parser.add_argument("--profile", choices=ProjectPackager.PROFILES, default="release")
    args = parser.parse_args()
    report = ProjectPackager.build(args.project, args.output, args.profile)
    print(json.dumps({
        "archive": str(report.archive),
        "files": report.files,
        "bytes": report.bytes_written,
        "sha256": report.sha256,
        "profile": report.profile,
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
