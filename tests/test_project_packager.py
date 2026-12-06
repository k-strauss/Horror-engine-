"""Tests du packaging reproductible et sécurisé des projets."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
import zipfile

from engine.build import ProjectPackager
from engine.assets import AssetDatabase
from engine.project import ProjectManager
from engine.scene import Scene, SceneSerializer


class ProjectPackagerTests(unittest.TestCase):
    def _project(self, directory: str):
        project = ProjectManager.create(directory, "Asile")
        scene = Scene("Niveau principal")
        SceneSerializer.save(scene, project.resolve(project.default_scene))
        (project.assets_directory / "readme.txt").write_text("textures et sons", encoding="utf-8")
        AssetDatabase(project.root).scan()
        return project

    def test_build_contains_scene_assets_and_hash_manifest(self):
        with tempfile.TemporaryDirectory() as directory:
            project = self._project(directory)
            report = ProjectPackager.build(project)
            self.assertTrue(report.archive.is_file())
            with zipfile.ZipFile(report.archive) as archive:
                names = set(archive.namelist())
                self.assertIn("project.horror", names)
                self.assertIn(".horror_assets.json", names)
                self.assertIn("Scenes/Main.scene.json", names)
                self.assertIn("Assets/readme.txt", names)
                manifest = json.loads(archive.read("build_manifest.json"))
                self.assertEqual(manifest["format"], "horror_engine_build")
                self.assertEqual(manifest["default_scene"], "Scenes/Main.scene.json")
                entry = next(item for item in manifest["files"] if item["path"] == "Assets/readme.txt")
                self.assertEqual(entry["sha256"], hashlib.sha256(b"textures et sons").hexdigest())

    def test_identical_project_builds_are_byte_reproducible(self):
        with tempfile.TemporaryDirectory() as directory:
            project = self._project(directory)
            first = ProjectPackager.build(project, Path(directory) / "one.zip")
            second = ProjectPackager.build(project, Path(directory) / "two.zip")
            self.assertEqual(first.sha256, second.sha256)

    def test_rejects_missing_or_invalid_default_scene(self):
        with tempfile.TemporaryDirectory() as directory:
            project = ProjectManager.create(directory, "Vide")
            with self.assertRaises(FileNotFoundError):
                ProjectPackager.build(project)

    def test_rejects_symlinked_asset(self):
        with tempfile.TemporaryDirectory() as directory:
            project = self._project(directory)
            outside = Path(directory) / "outside.txt"
            outside.write_text("outside", encoding="utf-8")
            link = project.assets_directory / "escape.txt"
            try:
                link.symlink_to(outside)
            except (OSError, NotImplementedError):
                self.skipTest("Création de symlink non autorisée sur cette plateforme")
            with self.assertRaises(ValueError):
                ProjectPackager.build(project)


if __name__ == "__main__":
    unittest.main()
