"""Tests de l'importeur glTF/GLB avec des fixtures minimales synthétiques."""
import json
from pathlib import Path
import struct
import tempfile
import unittest

from engine.assets import GltfImporter, GltfImportError


class GltfImporterTests(unittest.TestCase):
    def _fixture(self, root: Path):
        positions = struct.pack("<9f", 0, 0, 0, 1, 0, 0, 0, 1, 0)
        indices = struct.pack("<3H", 0, 1, 2)
        binary = positions + indices
        (root / "mesh.bin").write_bytes(binary)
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
            "materials": [{
                "pbrMetallicRoughness": {
                    "baseColorFactor": [0.2, 0.3, 0.4, 1],
                    "metallicFactor": 0.65,
                    "roughnessFactor": 0.3,
                }
            }],
            "meshes": [{
                "name": "Wall",
                "primitives": [{
                    "attributes": {"POSITION": 0},
                    "indices": 1,
                    "material": 0,
                }],
            }],
        }
        return document, binary

    def test_imports_external_buffer_and_pbr_material(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            document, _ = self._fixture(root)
            path = root / "wall.gltf"
            path.write_text(json.dumps(document), encoding="utf-8")
            imported = GltfImporter.load(path)
            self.assertEqual(len(imported), 1)
            item = imported[0]
            self.assertEqual(item.name, "Wall_0")
            self.assertEqual(item.mesh.vertex_count, 3)
            self.assertEqual(item.mesh.triangle_count, 1)
            self.assertEqual(item.material.base_color, (0.2, 0.3, 0.4))
            self.assertAlmostEqual(item.material.metallic, 0.65)
            self.assertAlmostEqual(item.material.roughness, 0.3)
            self.assertEqual(len(item.mesh.normals), 3)

    def test_dependencies_lists_external_buffers_and_rejects_traversal(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            document, _ = self._fixture(root)
            path = root / "wall.gltf"
            path.write_text(json.dumps(document), encoding="utf-8")
            self.assertEqual(GltfImporter.dependencies(path), (root / "mesh.bin",))
            document["buffers"][0]["uri"] = "../outside.bin"
            path.write_text(json.dumps(document), encoding="utf-8")
            with self.assertRaises(GltfImportError):
                GltfImporter.dependencies(path)

    def test_imports_glb_binary_container(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            document, binary = self._fixture(root)
            del document["buffers"][0]["uri"]
            json_chunk = json.dumps(document).encode("utf-8")
            json_chunk += b" " * ((4 - len(json_chunk) % 4) % 4)
            binary += b"\x00" * ((4 - len(binary) % 4) % 4)
            total = 12 + 8 + len(json_chunk) + 8 + len(binary)
            glb = struct.pack("<4sII", b"glTF", 2, total)
            glb += struct.pack("<II", len(json_chunk), 0x4E4F534A) + json_chunk
            glb += struct.pack("<II", len(binary), 0x004E4942) + binary
            path = root / "wall.glb"
            path.write_bytes(glb)
            self.assertEqual(GltfImporter.load(path)[0].mesh.triangle_count, 1)

    def test_rejects_traversal_and_non_triangle_primitives(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            document, _ = self._fixture(root)
            document["buffers"][0]["uri"] = "../outside.bin"
            path = root / "bad.gltf"
            path.write_text(json.dumps(document), encoding="utf-8")
            with self.assertRaises(GltfImportError):
                GltfImporter.load(path)
            document, _ = self._fixture(root)
            document["meshes"][0]["primitives"][0]["mode"] = 1
            path.write_text(json.dumps(document), encoding="utf-8")
            with self.assertRaises(GltfImportError):
                GltfImporter.load(path)

    def test_rejects_out_of_range_accessor(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            document, _ = self._fixture(root)
            document["accessors"][0]["count"] = 100
            path = root / "bad.gltf"
            path.write_text(json.dumps(document), encoding="utf-8")
            with self.assertRaises(GltfImportError):
                GltfImporter.load(path)


if __name__ == "__main__":
    unittest.main()
