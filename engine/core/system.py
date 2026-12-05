"""Classe de base des systèmes internes de HORROR ENGINE."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from .engine import Engine


class EngineSystem:
    """Interface commune des systèmes enregistrés auprès du noyau.

    Les méthodes sont volontairement vides : un système ne surcharge que les
    étapes dont il a besoin. L'ordre d'exécution est défini par sa priorité.
    """

    name = "system"
    priority = 0

    def initialize(self, engine: "Engine") -> None:
        """Appelé une fois lorsque le noyau et OpenGL sont initialisés."""

    def handle_event(self, event: Any) -> None:
        """Reçoit chaque événement Pygame après le traitement du noyau."""

    def update(self, delta_time: float) -> None:
        """Met à jour la logique du système à chaque image."""

    def render(self) -> None:
        """Ajoute le rendu du système avant la présentation de l'image."""

    def shutdown(self) -> None:
        """Libère les ressources appartenant au système."""
