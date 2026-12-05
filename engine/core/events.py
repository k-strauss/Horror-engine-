"""Bus d'événements léger pour les systèmes du moteur."""

from __future__ import annotations

import logging
from collections import defaultdict
from collections.abc import Callable
from typing import Any

LOGGER = logging.getLogger("horror_engine.events")
EventCallback = Callable[[Any], None]


class EventBus:
    """Permet aux systèmes de communiquer sans dépendances directes."""

    def __init__(self) -> None:
        self._listeners: dict[str, list[EventCallback]] = defaultdict(list)

    def subscribe(self, event_name: str, callback: EventCallback) -> None:
        """Abonne une fonction à un événement. Les doublons sont ignorés."""
        self._validate_name(event_name)
        if not callable(callback):
            raise TypeError("Le callback d'un événement doit être appelable.")
        if callback not in self._listeners[event_name]:
            self._listeners[event_name].append(callback)

    def unsubscribe(self, event_name: str, callback: EventCallback) -> bool:
        """Désabonne un callback. Retourne False s'il n'était pas inscrit."""
        listeners = self._listeners.get(event_name)
        if not listeners or callback not in listeners:
            return False
        listeners.remove(callback)
        if not listeners:
            self._listeners.pop(event_name, None)
        return True

    def emit(self, event_name: str, payload: Any = None) -> int:
        """Diffuse un événement et retourne le nombre de callbacks appelés.

        Une copie de la liste est utilisée : un abonnement modifié pendant la
        diffusion ne perturbe pas l'événement en cours. Une erreur de callback
        est journalisée sans empêcher les autres abonnés de recevoir l'événement.
        """
        self._validate_name(event_name)
        callbacks = tuple(self._listeners.get(event_name, ()))
        called = 0
        for callback in callbacks:
            try:
                callback(payload)
                called += 1
            except Exception:
                LOGGER.exception("Erreur dans un abonné de l'événement '%s'.", event_name)
        return called

    def clear(self) -> None:
        """Supprime tous les abonnements, notamment à l'arrêt du moteur."""
        self._listeners.clear()

    @staticmethod
    def _validate_name(event_name: str) -> None:
        if not isinstance(event_name, str) or not event_name.strip():
            raise ValueError("Le nom d'un événement doit être une chaîne non vide.")
