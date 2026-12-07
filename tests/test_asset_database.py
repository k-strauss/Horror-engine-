"""Tests de la base d'assets sans initialisation graphique."""
import json
from pathlib import Path
import tempfile
import unittest

from engine.assets import AssetDatabase


class AssetDatabaseTests(unittest.TestCase):
    def test_scan_classifies_hashes_and_preserves_guids(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            texture = root / "Assets" / "Textures" / "wall.png"
            texture.parent.mkdir(parents=True)
            texture.write_bytes(b"texture-data")
            database = AssetDatabase(root)
            first = database.scan()
            self.assertEqual(len(first), 1)
            self.assertEqual(first[0].kind, "texture")
            self.assertEqual(len(first[0].sha256), 64)
            guid = first[0].guid

            texture.write_bytes(b"updated-texture-data")
            second = database.scan()
            self.assertEqual(second[0].guid, guid)
            self.assertNotEqual(second[0].sha256, first[0].sha256)
            reopened = AssetDatabase(root)
            self.assertEqual(reopened.resolve(guid), texture.resolve())

    def test_rename_and_move_preserves_guid_when_content_is_unique(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            original = root / "Assets" / "Models" / "door.glb"
            original.parent.mkdir(parents=True)
            original.write_bytes(b"unique-model-content")
            database = AssetDatabase(root)
            record = database.scan()[0]

            destination = root / "Assets" / "Environment" / "doors" / "main_door.glb"
            destination.parent.mkdir(parents=True)
            original.rename(destination)
            moved = database.scan()[0]

            self.assertEqual(moved.guid, record.guid)
            self.assertEqual(moved.path, "Assets/Environment/doors/main_door.glb")
            reopened = AssetDatabase(root)
            self.assertEqual(reopened.resolve(record.guid), destination.resolve())

    def test_duplicate_content_does_not_guess_guid_during_move(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            original = root / "Assets" / "first.bin"
            original.parent.mkdir(parents=True)
            original.write_bytes(b"same-content")
            database = AssetDatabase(root)
            original_record = database.scan()[0]

            original.rename(root / "Assets" / "renamed.bin")
            (root / "Assets" / "copy.bin").write_bytes(b"same-content")
            records = database.scan()

            self.assertEqual(len(records), 2)
            self.assertEqual(len({record.guid for record in records}), 2)
            self.assertNotEqual(
                next(record for record in records if record.path.endswith("renamed.bin")).guid,
                original_record.guid,
            )

    def test_guid_is_not_reused_when_original_path_still_exists(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            original = root / "Assets" / "original.bin"
            original.parent.mkdir(parents=True)
            original.write_bytes(b"old-content")
            database = AssetDatabase(root)
            original_record = database.scan()[0]

            original.write_bytes(b"new-content")
            (root / "Assets" / "copy.bin").write_bytes(b"old-content")
            records = database.scan()

            self.assertEqual(len(records), 2)
            self.assertEqual(len({record.guid for record in records}), 2)
            self.assertEqual(
                next(record for record in records if record.path.endswith("original.bin")).guid,
                original_record.guid,
            )
            self.assertNotEqual(
                next(record for record in records if record.path.endswith("copy.bin")).guid,
                original_record.guid,
            )

    def test_rejects_malformed_asset_metadata_and_outside_assets_path(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / ".horror_assets.json").write_text(json.dumps({
                "format": "horror_engine_asset_database", "version": 1,
                "assets": [{
                    "guid": "not-a-guid", "path": "Assets/file.bin",
                    "kind": "unknown", "size_bytes": 1,
                    "sha256": "0" * 64, "mtime_ns": 0,
                }],
            }), encoding="utf-8")
            with self.assertRaises(ValueError):
                AssetDatabase(root)

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / ".horror_assets.json").write_text(json.dumps({
                "format": "horror_engine_asset_database", "version": 1,
                "assets": [{
                    "guid": "00000000-0000-0000-0000-000000000001",
                    "path": "../outside.bin", "kind": "unknown",
                    "size_bytes": 1, "sha256": "0" * 64, "mtime_ns": 0,
                }],
            }), encoding="utf-8")
            with self.assertRaises(ValueError):
                AssetDatabase(root)

    def test_import_file_copies_and_indexes_asset(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "Project"
            root.mkdir()
            source = Path(directory) / "source.wav"
            source.write_bytes(b"audio")
            database = AssetDatabase(root)
            record = database.import_file(source, "Audio/door.wav")
            self.assertEqual(record.kind, "audio")
            self.assertEqual(database.resolve(record.guid).read_bytes(), b"audio")
            with self.assertRaises(FileExistsError):
                database.import_file(source, "Audio/door.wav")

    def test_rejects_paths_outside_project_and_assets(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "Project"
            root.mkdir()
            database = AssetDatabase(root)
            with self.assertRaises(ValueError):
                database._safe_path("../outside.txt")
            source = Path(directory) / "source.txt"
            source.write_text("x", encoding="utf-8")
            with self.assertRaises(ValueError):
                database.import_file(source, "../outside.txt")

    def test_corrupt_database_is_not_silently_overwritten(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / ".horror_assets.json").write_text(
                '{"format":"wrong","version":1,"assets":[]}', encoding="utf-8"
            )
            with self.assertRaises(ValueError):
                AssetDatabase(root)


if __name__ == "__main__":
    unittest.main()
