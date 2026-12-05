"""Point d'entrée de HORROR ENGINE.

Lancement depuis la racine du dépôt : python main.py
"""

from __future__ import annotations

import logging

from engine.core import Engine, EngineConfig
from engine.core.engine import configure_logging


def main() -> int:
    """Configure et démarre le noyau du moteur."""
    configure_logging()
    logger = logging.getLogger("horror_engine")

    config = EngineConfig(
        title="HORROR ENGINE — Éditeur 3D",
        width=1280,
        height=720,
        target_fps=144,
        resizable=True,
        vsync=True,
    )

    try:
        engine = Engine(config)
        engine.run()
        return 0
    except Exception as error:
        logger.critical("Le moteur n'a pas pu démarrer : %s", error, exc_info=True)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
