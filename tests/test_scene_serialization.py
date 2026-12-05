"""Tests de sauvegarde, chargement et validation des scènes."""
import json
import tempfile
import unittest
from pathlib import Path

from engine.geometry import MeshComponent, create_cube, create_plane
from engine.math import Quaternion, Transform, Vector3
from engine.scene import GameObject, Scene
from engine.scene.serialization import SceneSerializer


class SceneSerializationTests(unittest.TestCase):
    def make_scene(self):
        scene = Scene("Laboratoire abandonné", "scene-test-id")
        root = GameObject(
            "Porte principale",
            Transform(Vector3(2, 1, -3), Quaternion.from_axis_angle(Vector3.UP, 0.4), Vector3(1, 2, 1)),
            "root-id",
        )
        root.active = False
        mesh_component = root.add_component(MeshComponent(create_cube(2)))
        mesh_component.enabled = False
        child = GameObject("Sol", Transform(position=Vector3(0, -2, 0)), "child-id")
        child.add_component(MeshComponent(create_plane(8)))
        root.add_child(child)
        scene.add_object(root)
        scene.add_object(GameObject("Point lumineux", object_id="light-id"))
        return scene

    def test_round_trip_preserves_scene_hierarchy_transforms_and_mesh_data(self):
        original = self.make_scene()
        restored = SceneSerializer.from_dict(SceneSerializer.to_dict(original))
        self.assertEqual(restored.id, original.id)
        self.assertEqual(restored.name, original.name)
        self.assertEqual([obj.id for obj in restored.root_objects], ["root-id", "light-id"])
        root = restored.find_by_id("root-id")
        child = restored.find_by_id("child-id")
        self.assertEqual(root.name, "Porte principale")
        self.assertFalse(root.active)
        self.assertEqual(root.transform.position, Vector3(2, 1, -3))
        self.assertAlmostEqual(root.transform.rotation.y, original.find_by_id("root-id").transform.rotation.y)
        self.assertEqual(root.transform.scale, Vector3(1, 2, 1))
        self.assertFalse(root.get_component(MeshComponent).enabled)
        self.assertEqual(root.get_component(MeshComponent).mesh, original.find_by_id("root-id").get_component(MeshComponent).mesh)
        self.assertIs(child.parent, root)
        self.assertEqual(child.get_component(MeshComponent).mesh.triangle_count, 2)

    def test_save_and_load_file_round_trip(self):
        scene = self.make_scene()
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "projects" / "scene.json"
            saved = SceneSerializer.save(scene, path)
            loaded = SceneSerializer.load(path)
            self.assertEqual(saved, path)
            self.assertEqual(loaded.find_by_id("child-id").parent.id, "root-id")

    def test_invalid_format_and_version_are_rejected(self):
        with self.assertRaises(ValueError):
            SceneSerializer.from_dict({"format": "other", "version": 1})
        data = SceneSerializer.to_dict(self.make_scene())
        data["version"] = 99
        with self.assertRaises(ValueError):
            SceneSerializer.from_dict(data)
        data["version"] = 1.0
        with self.assertRaises(ValueError):
            SceneSerializer.from_dict(data)

    def test_invalid_mesh_indices_are_rejected(self):
        data = SceneSerializer.to_dict(self.make_scene())
        mesh = data["scene"]["objects"][0]["components"][0]["mesh"]
        mesh["indices"][0] = 999999
        with self.assertRaises(ValueError):
            SceneSerializer.from_dict(data)

    def test_non_finite_numbers_are_rejected(self):
        data = SceneSerializer.to_dict(self.make_scene())
        data["scene"]["objects"][0]["transform"]["position"][0] = float("nan")
        with self.assertRaises(ValueError):
            SceneSerializer.from_dict(data)

    def test_unknown_components_are_not_silently_discarded(self):
        scene = self.make_scene()
        class Unsupported:
            pass
        unsupported = Unsupported()
        unsupported.game_object = None
        unsupported.enabled = True
        scene.root_objects[0]._components.append(unsupported)
        with self.assertRaises(TypeError):
            SceneSerializer.to_dict(scene)

    def test_duplicate_object_ids_are_rejected(self):
        data = SceneSerializer.to_dict(self.make_scene())
        data["scene"]["objects"][1]["id"] = "root-id"
        with self.assertRaises(ValueError):
            SceneSerializer.from_dict(data)

    def test_corrupt_json_and_missing_files_are_reported(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "broken.json"
            path.write_text("{bad json", encoding="utf-8")
            with self.assertRaises(ValueError):
                SceneSerializer.load(path)
            with self.assertRaises(FileNotFoundError):
                SceneSerializer.load(Path(directory) / "missing.json")

    def test_save_replaces_existing_file_with_valid_json(self):
        scene = self.make_scene()
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "scene.json"
            path.write_text("old data", encoding="utf-8")
            SceneSerializer.save(scene, path)
            parsed = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(parsed["format"], "horror_engine_scene")
            self.assertFalse(any(item.suffix == ".tmp" for item in path.parent.iterdir()))


if __name__ == "__main__":
    unittest.main()
