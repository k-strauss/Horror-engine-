"""Tests de création et validation de projets."""
import json
from pathlib import Path
import tempfile
import unittest

from engine.project import ProjectManager


class ProjectManagerTests(unittest.TestCase):
    def test_create_and_reopen_project(self):
        with tempfile.TemporaryDirectory() as directory:
            project = ProjectManager.create(directory, "Hôpital abandonné")
            self.assertTrue(project.assets_directory.is_dir())
            self.assertTrue(project.scenes_directory.is_dir())
            self.assertTrue(project.builds_directory.is_dir())
            project.settings["render_quality"] = "high"
            project.save()

            opened = ProjectManager.open(project.root)
            self.assertEqual(opened.name, "Hôpital abandonné")
            self.assertEqual(opened.project_id, project.project_id)
            self.assertEqual(opened.version, 2)
            self.assertEqual(opened.settings["render_quality"], "high")
            self.assertEqual(opened.default_scene, "Scenes/Main.scene.json")

    def test_rejects_non_empty_destination_and_invalid_names(self):
        with tempfile.TemporaryDirectory() as directory:
            occupied = Path(directory) / "Occupied"
            occupied.mkdir()
            (occupied / "keep.txt").write_text("keep", encoding="utf-8")
            with self.assertRaises(FileExistsError):
                ProjectManager.create(directory, "Occupied")
            with self.assertRaises(ValueError):
                ProjectManager.create(directory, "../escape")

    def test_rejects_unsupported_or_corrupt_manifest(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest = root / "project.horror"
            manifest.write_text("{broken", encoding="utf-8")
            with self.assertRaises(ValueError):
                ProjectManager.open(manifest)

            manifest.write_text(json.dumps({
                "format": "horror_engine_project", "version": 99,
                "name": "Bad", "default_scene": "Scenes/Main.scene.json",
                "settings": {},
            }), encoding="utf-8")
            with self.assertRaises(ValueError):
                ProjectManager.open(manifest)

    def test_v1_manifest_migrates_with_exact_backup_and_stable_project_id(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest = root / "project.horror"
            legacy = {
                "format": "horror_engine_project", "version": 1,
                "name": "Ancien projet", "default_scene": "Scenes/Main.scene.json",
                "settings": {"quality": "high"},
            }
            original = json.dumps(legacy, ensure_ascii=False, indent=2).encode("utf-8")
            manifest.write_bytes(original)

            migrated = ProjectManager.open(manifest)
            self.assertEqual(migrated.version, 2)
            self.assertTrue(migrated.project_id)
            backups = list(root.glob("project.horror.v1-*.bak"))
            self.assertEqual(len(backups), 1)
            self.assertEqual(backups[0].read_bytes(), original)

            reopened = ProjectManager.open(manifest)
            self.assertEqual(reopened.project_id, migrated.project_id)
            self.assertEqual(json.loads(manifest.read_text(encoding="utf-8"))["version"], 2)

    def test_v2_manifest_rejects_invalid_project_id(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "project.horror").write_text(json.dumps({
                "format": "horror_engine_project", "version": 2,
                "name": "Bad", "project_id": "../invalid",
                "default_scene": "Scenes/Main.scene.json", "settings": {},
            }), encoding="utf-8")
            with self.assertRaises(ValueError):
                ProjectManager.open(root)

    def test_rejects_default_scene_path_traversal(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "project.horror").write_text(json.dumps({
                "format": "horror_engine_project", "version": 1,
                "name": "Bad", "default_scene": "../outside.scene",
                "settings": {},
            }), encoding="utf-8")
            with self.assertRaises(ValueError):
                ProjectManager.open(root)


if __name__ == "__main__":
    unittest.main()
