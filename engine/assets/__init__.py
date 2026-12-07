"""Gestion des ressources et de leurs identifiants stables."""
from .database import AssetDatabase, AssetRecord
from .dependencies import AssetDependencyGraph, DependencyIssue, DependencyReport
from .gltf import GltfImporter, GltfImportError, ImportedPrimitive
from .resolver import AssetResolver, AssetResolutionReport

__all__ = ["AssetDatabase", "AssetRecord", "AssetDependencyGraph", "DependencyIssue", "DependencyReport", "GltfImporter", "GltfImportError", "ImportedPrimitive", "AssetResolver", "AssetResolutionReport"]
