"""Composant de scène associant un maillage à un GameObject."""

from __future__ import annotations

from engine.scene import Component
from .mesh import MeshData


class MeshComponent(Component):
    """Référence un maillage CPU ; son envoi GPU sera géré par le renderer."""

    def __init__(self, mesh: MeshData) -> None:
        super().__init__()
        if not isinstance(mesh, MeshData):
            raise TypeError("MeshComponent attend une instance de MeshData.")
        self.mesh = mesh
