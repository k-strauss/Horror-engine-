"""Enregistrement et orchestration du cycle de vie des systèmes moteur."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from .system import EngineSystem

if TYPE_CHECKING:
    from .engine import Engine

LOGGER = logging.getLogger("horror_engine.systems")


class SystemManager:
    """Coordonne l'initialisation, les événements, les mises à jour et l'arrêt."""

    def __init__(self) -> None:
        self._systems: list[EngineSystem] = []
        self._initialized_systems: list[EngineSystem] = []
        self._started = False
        self._initializing = False

    @property
    def systems(self) -> tuple[EngineSystem, ...]:
        """Vue en lecture seule des systèmes dans leur ordre d'exécution."""
        return tuple(self._systems)

    @property
    def started(self) -> bool:
        return self._started

    def register(self, system: EngineSystem) -> None:
        """Enregistre un système uniquement avant le cycle d'initialisation."""
        if self._started or self._initializing:
            raise RuntimeError("Impossible d'ajouter un système pendant ou après le démarrage.")
        if not isinstance(system, EngineSystem):
            raise TypeError("Un système doit hériter de EngineSystem.")
        name = getattr(system, "name", None)
        if not isinstance(name, str) or not name.strip():
            raise ValueError("Chaque système doit posséder un nom non vide.")
        if any(existing.name == name for existing in self._systems):
            raise ValueError(f"Un système nommé '{name}' est déjà enregistré.")
        self._systems.append(system)
        self._systems.sort(key=lambda item: (item.priority, item.name))

    def initialize(self, engine: "Engine") -> None:
        """Initialise les systèmes dans l'ordre ; annule les précédents en cas d'erreur."""
        if self._started:
            return
        self._initializing = True
        try:
            # Le tuple évite toute modification de la séquence parcourue.
            for system in tuple(self._systems):
                system.initialize(engine)
                self._initialized_systems.append(system)
            self._started = True
            LOGGER.info("%d système(s) initialisé(s).", len(self._initialized_systems))
        except Exception:
            LOGGER.exception("Échec de l'initialisation d'un système moteur.")
            self.shutdown()
            raise
        finally:
            self._initializing = False

    def dispatch_event(self, event: object) -> None:
        """Transmet un événement à tous les systèmes initialisés."""
        for system in tuple(self._initialized_systems):
            system.handle_event(event)

    def update(self, delta_time: float) -> None:
        """Met à jour les systèmes dans l'ordre de priorité."""
        for system in tuple(self._initialized_systems):
            system.update(delta_time)

    def render(self) -> None:
        """Appelle le rendu des systèmes avant l'échange des buffers."""
        for system in tuple(self._initialized_systems):
            system.render()

    def shutdown(self) -> None:
        """Arrête les systèmes dans l'ordre inverse et reste idempotent."""
        for system in reversed(self._initialized_systems):
            try:
                system.shutdown()
            except Exception:
                LOGGER.exception("Erreur pendant l'arrêt du système '%s'.", system.name)
        self._initialized_systems.clear()
        self._started = False
