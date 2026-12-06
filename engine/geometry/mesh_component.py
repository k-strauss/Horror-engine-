"""Composant de scène associant un maillage à un GameObject."""

from __future__ import annotations

from engine.scene import Component
from engine.material import Material
from .mesh import MeshData


class MeshComponent(Component):
    """Référence un maillage CPU ; son envoi GPU sera géré par le renderer."""

    def __init__(self, mesh: MeshData, material: Material | None = None) -> None:
        super().__init__()
        if not isinstance(mesh, MeshData):
            raise TypeError("MeshComponent attend une instance de MeshData.")
        if material is not None and not isinstance(material, Material):
            raise TypeError("MeshComponent attend un Material ou None.")
        self.mesh = mesh
        self.material = material or Material()
