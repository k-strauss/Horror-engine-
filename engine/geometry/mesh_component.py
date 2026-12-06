"""Composant de scène associant un maillage à un GameObject."""

from __future__ import annotations

from uuid import UUID

from engine.scene import Component
from engine.material import Material
from .mesh import MeshData


class MeshComponent(Component):
    """Référence un maillage CPU ; son envoi GPU sera géré par le renderer."""

    def __init__(self, mesh: MeshData, material: Material | None = None, asset_guid: str | None = None, source_mesh_index: int | None = None, primitive_index: int | None = None) -> None:
        super().__init__()
        if not isinstance(mesh, MeshData):
            raise TypeError("MeshComponent attend une instance de MeshData.")
        if material is not None and not isinstance(material, Material):
            raise TypeError("MeshComponent attend un Material ou None.")
        if asset_guid is not None:
            if not isinstance(asset_guid, str):
                raise ValueError("Le GUID d'asset doit être une chaîne UUID ou None.")
            try:
                asset_guid = str(UUID(asset_guid))
            except (ValueError, AttributeError) as error:
                raise ValueError("Le GUID d'asset doit être un UUID valide.") from error
        self.mesh = mesh
        self.material = material or Material()
        for label, value in (("source_mesh_index", source_mesh_index), ("primitive_index", primitive_index)):
            if value is not None and (isinstance(value, bool) or not isinstance(value, int) or value < 0):
                raise ValueError(f"{label} doit être un entier positif ou None.")
        if (source_mesh_index is None) != (primitive_index is None):
            raise ValueError("Les index source du maillage doivent être fournis ensemble.")
        self.asset_guid = asset_guid
        self.source_mesh_index = source_mesh_index
        self.primitive_index = primitive_index
