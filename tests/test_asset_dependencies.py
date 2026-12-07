"""Tests du graphe de dépendances d'assets."""
import json
from pathlib import Path
import tempfile
import unittest

from engine.assets import AssetDatabase, AssetDependencyGraph


class AssetDependencyGraphTests(unittest.TestCase):
    def test_detects_edges_missing_references_and_cycles(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            assets = root / "Assets"
            assets.mkdir()
            (assets / "A.json").write_text(json.dumps({
                "asset_path": "B.json",
                "texture_path": "Textures/missing.png",
            }), encoding="utf-8")
            (assets / "B.json").write_text(json.dumps({
                "asset_path": "A.json",
            }), encoding="utf-8")
            database = AssetDatabase(root)
            database.scan()

            report = AssetDependencyGraph(database).analyze()
            self.assertEqual(len(report.edges), 2)
            self.assertEqual(len(report.missing), 1)
            self.assertIn("référence introuvable", report.missing[0].reason)
            self.assertEqual(len(report.cycles), 1)
            self.assertFalse(report.is_valid)

    def test_detects_self_reference_as_cycle(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            assets = root / "Assets"
            assets.mkdir()
            (assets / "self.json").write_text(json.dumps({"asset_path": "self.json"}), encoding="utf-8")
            database = AssetDatabase(root)
            database.scan()
            report = AssetDependencyGraph(database).analyze()
            self.assertEqual(len(report.edges), 1)
            self.assertEqual(len(report.cycles), 1)

    def test_large_dependency_chain_does_not_hit_python_recursion_limit(self):
        with tempfile.TemporaryDirectory() as directory:
            assets = Path(directory) / "Assets"
            assets.mkdir()
            count = 1100
            for index in range(count):
                target = f"asset_{(index + 1) % count:04d}.json"
                (assets / f"asset_{index:04d}.json").write_text(
                    json.dumps({"asset_path": target}), encoding="utf-8"
                )
            database = AssetDatabase(assets.parent)
            database.scan()
            report = AssetDependencyGraph(database).analyze()
            self.assertEqual(len(report.edges), count)
            self.assertEqual(len(report.cycles), 1)

    def test_reports_valid_guid_dependency(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            assets = root / "Assets"
            assets.mkdir()
            (assets / "mesh.glb").write_bytes(b"mesh")
            (assets / "scene.json").write_text("{}", encoding="utf-8")
            database = AssetDatabase(root)
            records = database.scan()
            mesh = next(item for item in records if item.path.endswith("mesh.glb"))
            scene = assets / "scene.json"
            scene.write_text(json.dumps({"mesh_guid": mesh.guid}), encoding="utf-8")
            database.scan()

            report = AssetDependencyGraph(database).analyze()
            self.assertEqual(report.edges, ((next(item.guid for item in database.records if item.path.endswith("scene.json")), mesh.guid),))
            self.assertFalse(report.missing)
            self.assertFalse(report.cycles)


if __name__ == "__main__":
    unittest.main()
