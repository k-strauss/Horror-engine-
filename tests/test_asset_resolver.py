"""Tests du rechargement de maillages via GUID et du cache SHA-256."""
import json
from pathlib import Path
import struct
import tempfile
import unittest

from engine.assets import AssetDatabase, AssetResolver
from engine.geometry import MeshComponent, create_cube
from engine.material import Material
from engine.scene import GameObject, Scene


class AssetResolverTests(unittest.TestCase):
    def _model(self, directory: Path, mesh_name: str = "Wall") -> Path:
        positions = struct.pack("<9f", 0, 0, 0, 1, 0, 0, 0, 1, 0)
        indices = struct.pack("<3H", 0, 1, 2)
        binary = positions + indices
        (directory / "mesh.bin").write_bytes(binary)
        document = {
            "asset": {"version": "2.0"},
            "buffers": [{"uri": "mesh.bin", "byteLength": len(binary)}],
            "bufferViews": [
                {"buffer": 0, "byteOffset": 0, "byteLength": len(positions)},
                {"buffer": 0, "byteOffset": len(positions), "byteLength": len(indices)},
            ],
            "accessors": [
                {"bufferView": 0, "componentType": 5126, "count": 3, "type": "VEC3"},
                {"bufferView": 1, "componentType": 5123, "count": 3, "type": "SCALAR"},
            ],
            "meshes": [{
                "name": mesh_name,
                "primitives": [{"attributes": {"POSITION": 0}, "indices": 1}],
            }],
        }
        path = directory / "wall.gltf"
        path.write_text(json.dumps(document), encoding="utf-8")
        return path

    def test_resolves_scene_mesh_and_preserves_material_override(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source_dir = root / "source"
            source_dir.mkdir()
            source = self._model(source_dir)
            project = root / "project"
            project.mkdir()
            database = AssetDatabase(project)
            database.import_file(source_dir / "mesh.bin", "Models/mesh.bin")
            record = database.import_file(source, "Models/wall.gltf")
            material = Material(base_color=(0.8, 0.1, 0.2))
            obj = GameObject("Mur")
            obj.add_component(MeshComponent(
                create_cube(), material, asset_guid=record.guid,
                source_mesh_index=0, primitive_index=0,
            ))
            scene = Scene("GUID")
            scene.add_object(obj)
            resolver = AssetResolver(database)
            report = resolver.resolve_scene(scene)
            component = obj.get_component(MeshComponent)
            self.assertEqual(report.resolved, 1)
            self.assertEqual(report.unresolved, ())
            self.assertEqual(component.mesh.vertex_count, 3)
            self.assertIs(component.material, material)
            self.assertEqual(resolver.cached_model_count, 1)

    def test_changed_source_hash_reimports_and_cache_is_bounded(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source_dir = root / "source"
            source_dir.mkdir()
            source = self._model(source_dir, "First")
            project = root / "project"
            project.mkdir()
            database = AssetDatabase(project)
            database.import_file(source_dir / "mesh.bin", "Models/mesh.bin")
            record = database.import_file(source, "Models/wall.gltf")
            obj = GameObject("Mur")
            obj.add_component(MeshComponent(
                create_cube(), asset_guid=record.guid,
                source_mesh_index=0, primitive_index=0,
            ))
            scene = Scene("Hot reload")
            scene.add_object(obj)
            resolver = AssetResolver(database, max_cached_models=1)
            self.assertEqual(resolver.resolve_scene(scene).resolved, 1)
            model_path = database.resolve(record.guid)
            payload = json.loads(model_path.read_text(encoding="utf-8"))
            payload["meshes"][0]["name"] = "Second"
            model_path.write_text(json.dumps(payload), encoding="utf-8")
            database.scan()
            self.assertEqual(resolver.resolve_scene(scene).resolved, 1)
            self.assertEqual(resolver.cached_model_count, 1)
            self.assertEqual(obj.get_component(MeshComponent).mesh.name, "Second_0")


if __name__ == "__main__":
    unittest.main()
