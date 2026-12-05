"""Base des composants attachables aux objets d'une scène."""
from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .game_object import GameObject

class Component:
    """Brique fonctionnelle optionnelle d'un GameObject."""
    def __init__(self) -> None:
        self.game_object: GameObject | None = None
        self.enabled = True

    def on_attach(self, game_object: GameObject) -> None:
        """Appelé après l'attachement au GameObject."""

    def on_detach(self) -> None:
        """Appelé avant le détachement du GameObject."""

    def update(self, delta_time: float) -> None:
        """Mise à jour du composant."""
