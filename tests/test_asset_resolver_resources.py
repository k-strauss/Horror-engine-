"""Tests de résolution GUID des textures et des sons dans les scènes."""
import tempfile
import unittest
from pathlib import Path

from engine.assets import AssetDatabase, AssetResolver
from engine.geometry import MeshComponent, create_cube
from engine.material import Material
from engine.scene import AudioSourceComponent, GameObject, Scene


class AssetResolverResourceTests(unittest.TestCase):
    def test_resolves_texture_and_audio_guid_to_project_relative_paths(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "Assets" / "Textures").mkdir(parents=True)
            (root / "Assets" / "Audio").mkdir(parents=True)
            (root / "Assets" / "Textures" / "metal.png").write_bytes(b"texture-data")
            (root / "Assets" / "Audio" / "ambience.wav").write_bytes(b"audio-data")
            database = AssetDatabase(root)
            records = database.scan()
            texture = next(item for item in records if item.kind == "texture")
            audio = next(item for item in records if item.kind == "audio")

            scene = Scene("GUID resources")
            obj = GameObject("Room")
            obj.add_component(MeshComponent(
                create_cube(),
                Material(texture_path="old/metal.png", texture_guid=texture.guid),
            ))
            obj.add_component(AudioSourceComponent("old/ambience.wav", sound_guid=audio.guid))
            scene.add_object(obj)

            report = AssetResolver(database).resolve_scene(scene)
            self.assertEqual(report.resolved, 2)
            self.assertFalse(report.unresolved)
            mesh = obj.get_component(MeshComponent)
            source = obj.get_component(AudioSourceComponent)
            self.assertEqual(mesh.material.texture_path, "Assets/Textures/metal.png")
            self.assertEqual(source.sound_path, "Assets/Audio/ambience.wav")

    def test_wrong_guid_asset_kind_is_reported_without_crashing(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "Assets").mkdir()
            (root / "Assets" / "sound.wav").write_bytes(b"audio")
            database = AssetDatabase(root)
            record = database.scan()[0]
            scene = Scene("Bad resource type")
            obj = GameObject("Wall")
            obj.add_component(MeshComponent(
                create_cube(), Material(texture_guid=record.guid)
            ))
            scene.add_object(obj)
            report = AssetResolver(database).resolve_scene(scene)
            self.assertEqual(report.resolved, 0)
            self.assertEqual(len(report.unresolved), 1)
            self.assertIn("texture", report.unresolved[0])


if __name__ == "__main__":
    unittest.main()
