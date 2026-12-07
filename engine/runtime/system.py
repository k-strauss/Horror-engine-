"""Contrat minimal des systèmes exécutés par le Runtime de jeu."""
from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .runtime import GameRuntime


class RuntimeSystem:
    """Interface de système Runtime, sans dépendance à Pygame ou OpenGL."""

    name = "runtime_system"
    priority = 0

    def initialize(self, runtime: "GameRuntime") -> None:
        """Alloue les ressources CPU et prépare le système."""

    def start(self) -> None:
        """Démarre la simulation du système."""

    def fixed_update(self, delta_time: float) -> None:
        """Mise à jour déterministe appelée à pas fixe."""

    def update(self, frame_delta: float) -> None:
        """Mise à jour non déterministe par frame (outils/présentation)."""

    def stop(self) -> None:
        """Arrête la simulation sans libérer les ressources."""

    def shutdown(self) -> None:
        """Libère les ressources détenues par le système."""
