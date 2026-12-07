"""Orchestration ordonnée et rollback des systèmes de jeu."""
from __future__ import annotations

import logging
from .system import RuntimeSystem

LOGGER = logging.getLogger("horror_engine.runtime.systems")


class RuntimeSystemManager:
    def __init__(self) -> None:
        self._systems: list[RuntimeSystem] = []
        self._initialized: list[RuntimeSystem] = []
        self._started: list[RuntimeSystem] = []
        self._initialization_complete = False
        self._start_complete = False
        self._locked = False

    @property
    def systems(self) -> tuple[RuntimeSystem, ...]:
        return tuple(self._systems)

    @property
    def initialized(self) -> bool:
        return self._initialization_complete

    @property
    def started(self) -> bool:
        return self._start_complete

    def register(self, system: RuntimeSystem) -> None:
        if self._locked:
            raise RuntimeError("Les systèmes Runtime doivent être enregistrés avant initialize().")
        if not isinstance(system, RuntimeSystem):
            raise TypeError("Un système Runtime doit hériter de RuntimeSystem.")
        if not isinstance(system.name, str) or not system.name.strip():
            raise ValueError("Un système Runtime doit avoir un nom non vide.")
        if any(item.name == system.name for item in self._systems):
            raise ValueError(f"Système Runtime dupliqué : {system.name}")
        self._systems.append(system)
        self._systems.sort(key=lambda item: (item.priority, item.name))

    def initialize(self, runtime) -> None:
        if self._initialization_complete:
            return
        self._locked = True
        try:
            for system in self._systems:
                # Inscrire avant l'appel : initialize() peut acquérir des ressources
                # puis échouer, et le rollback doit aussi libérer ce système.
                self._initialized.append(system)
                system.initialize(runtime)
            self._initialization_complete = True
        except Exception:
            try:
                self.shutdown()
            except Exception:
                # Ne jamais masquer l'exception initiale par une erreur de rollback.
                LOGGER.exception("Le rollback après échec d'initialisation a aussi rencontré une erreur.")
            raise

    def start(self) -> None:
        if self._start_complete:
            return
        if not self._initialization_complete or len(self._initialized) != len(self._systems):
            raise RuntimeError("Les systèmes Runtime ne sont pas tous initialisés.")
        try:
            for system in self._initialized:
                # Même règle pour start() : stop() doit tolérer un démarrage partiel.
                self._started.append(system)
                system.start()
            self._start_complete = True
        except Exception:
            try:
                self.shutdown()
            except Exception:
                LOGGER.exception("Le rollback après échec de démarrage a aussi rencontré une erreur.")
            raise

    def fixed_update(self, delta_time: float) -> None:
        for system in tuple(self._started):
            system.fixed_update(delta_time)

    def update(self, frame_delta: float) -> None:
        for system in tuple(self._started):
            system.update(frame_delta)

    def shutdown(self) -> None:
        first_error: Exception | None = None
        for system in reversed(self._started):
            try:
                system.stop()
            except Exception as error:
                LOGGER.exception("Erreur à l'arrêt du système Runtime %s.", system.name)
                first_error = first_error or error
        self._started.clear()
        self._start_complete = False
        for system in reversed(self._initialized):
            try:
                system.shutdown()
            except Exception as error:
                LOGGER.exception("Erreur de libération du système Runtime %s.", system.name)
                first_error = first_error or error
        self._initialized.clear()
        self._initialization_complete = False
        if first_error is not None:
            raise first_error
