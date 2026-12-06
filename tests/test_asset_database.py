"""Tests de la base d'assets sans initialisation graphique."""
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
