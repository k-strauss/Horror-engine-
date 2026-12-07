"""Tests headless du runtime indépendant de l'éditeur."""
from pathlib import Path
import tempfile
import unittest

from engine.project import ProjectManager
from engine.assets import AssetDatabase
from engine.material import Material
from engine.geometry import MeshComponent, create_cube
from engine.scene import AudioSourceComponent
from engine.runtime import GameRuntime, RuntimeState
from engine.runtime.system import RuntimeSystem
from engine.scene import GameObject, Scene
from engine.scene.serialization import SceneSerializer


class RuntimeTests(unittest.TestCase):
    def make_project(self, root: Path) -> Path:
        project = ProjectManager.create(root, "RuntimeTest")
        scene = Scene("Niveau test")
        scene.add_object(GameObject("Porte"))
        SceneSerializer.save(scene, project.resolve(project.default_scene))
        return project.root

    def test_import_runtime_does_not_import_graphics_stack(self):
        # Vérifie les dépendances chargées au runtime, pas seulement les imports directs.
        import subprocess
        import sys
        result = subprocess.run(
            [sys.executable, "-c",
             "import sys; import engine.runtime; "
             "assert 'OpenGL' not in sys.modules; "
             "import pygame; assert not pygame.display.get_init()"],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_load_start_step_and_shutdown_without_graphics(self):
        with tempfile.TemporaryDirectory() as directory:
            project_path = self.make_project(Path(directory))
            runtime = GameRuntime(project_path)
            runtime.initialize()
            self.assertEqual(runtime.state, RuntimeState.INITIALIZED)
            self.assertEqual(runtime.scene.name, "Niveau test")
            runtime.start()
            self.assertEqual(runtime.step(1 / 30), 2)
            self.assertEqual(runtime.stats.simulation_steps, 2)
            runtime.shutdown()
            runtime.shutdown()
            self.assertEqual(runtime.state, RuntimeState.STOPPED)

    def test_runtime_resolves_scene_texture_and_audio_guid_references(self):
        with tempfile.TemporaryDirectory() as directory:
            project = ProjectManager.create(Path(directory), "ResourceRuntime")
            texture_dir = project.resolve("Assets/Textures")
            audio_dir = project.resolve("Assets/Audio")
            texture_dir.mkdir(parents=True)
            audio_dir.mkdir(parents=True)
            (texture_dir / "wall.png").write_bytes(b"texture")
            (audio_dir / "wind.wav").write_bytes(b"audio")
            database = AssetDatabase(project.root)
            records = database.scan()
            texture = next(item for item in records if item.kind == "texture")
            audio = next(item for item in records if item.kind == "audio")

            scene = Scene("Crypte")
            wall = GameObject("Mur")
            wall.add_component(MeshComponent(
                create_cube(), Material(texture_guid=texture.guid)
            ))
            wall.add_component(AudioSourceComponent(sound_guid=audio.guid))
            scene.add_object(wall)
            SceneSerializer.save(scene, project.resolve(project.default_scene))

            runtime = GameRuntime(project)
            runtime.initialize()
            self.assertEqual(runtime.asset_resolution_report.resolved, 2)
            self.assertFalse(runtime.asset_resolution_report.unresolved)
            restored = runtime.scene.find_by_name("Mur")[0]
            self.assertEqual(
                restored.get_component(MeshComponent).material.texture_path,
                "Assets/Textures/wall.png",
            )
            self.assertEqual(
                restored.get_component(AudioSourceComponent).sound_path,
                "Assets/Audio/wind.wav",
            )
            runtime.shutdown()

    def test_runtime_systems_receive_fixed_and_frame_updates(self):
        class ProbeSystem(RuntimeSystem):
            name = "probe"
            def __init__(self):
                self.events = []
            def initialize(self, runtime):
                self.events.append("initialize")
            def start(self):
                self.events.append("start")
            def fixed_update(self, delta_time):
                self.events.append(("fixed", delta_time))
            def update(self, frame_delta):
                self.events.append(("update", frame_delta))
            def stop(self):
                self.events.append("stop")
            def shutdown(self):
                self.events.append("shutdown")

        with tempfile.TemporaryDirectory() as directory:
            runtime = GameRuntime(self.make_project(Path(directory)))
            probe = ProbeSystem()
            runtime.register_system(probe)
            runtime.initialize()
            runtime.start()
            runtime.step(1 / 30)
            runtime.shutdown()
            self.assertEqual(probe.events[0:2], ["initialize", "start"])
            self.assertEqual(sum(1 for item in probe.events if isinstance(item, tuple) and item[0] == "fixed"), 2)
            self.assertEqual(probe.events[-2:], ["stop", "shutdown"])

    def test_fixed_step_caps_delta_and_limits_substeps(self):
        with tempfile.TemporaryDirectory() as directory:
            project_path = self.make_project(Path(directory))
            runtime = GameRuntime(project_path, fixed_delta=0.1, max_frame_delta=1.0, max_substeps=2)
            runtime.initialize()
            runtime.start()
            self.assertEqual(runtime.step(0.95), 2)
            self.assertAlmostEqual(runtime.stats.dropped_time_seconds, 0.7)
            runtime.shutdown()

    def test_callbacks_run_in_order_and_shutdown_in_reverse(self):
        with tempfile.TemporaryDirectory() as directory:
            project_path = self.make_project(Path(directory))
            runtime = GameRuntime(project_path)
            events = []
            runtime.add_update_callback(lambda delta: events.append(("update", delta)))
            runtime.add_shutdown_callback(lambda: events.append("first"))
            runtime.add_shutdown_callback(lambda: events.append("second"))
            runtime.initialize()
            runtime.start()
            runtime.step(1 / 60)
            runtime.shutdown()
            self.assertEqual(events[0], ("update", 1 / 60))
            self.assertEqual(events[1:], ["second", "first"])

    def test_missing_default_scene_fails_without_leaking_running_state(self):
        with tempfile.TemporaryDirectory() as directory:
            project = ProjectManager.create(directory, "MissingScene")
            runtime = GameRuntime(project)
            with self.assertRaises(FileNotFoundError):
                runtime.initialize()
            self.assertEqual(runtime.state, RuntimeState.FAILED)

    def test_versioned_save_game_round_trip_and_project_isolation(self):
        with tempfile.TemporaryDirectory() as directory:
            project_path = self.make_project(Path(directory))
            runtime = GameRuntime(project_path)
            runtime.initialize()
            self.assertEqual(runtime.scene.name, "Niveau test")
            runtime.scene.name = "Niveau sauvegardé"
            save_path = runtime.save_game("slot_01")
            self.assertTrue(save_path.is_file())
            runtime.scene.name = "Scène modifiée"
            restored = runtime.load_game("slot_01")
            self.assertEqual(restored.name, "Niveau sauvegardé")
            runtime.shutdown()

            other_root = Path(directory) / "Other"
            other = ProjectManager.create(other_root, "OtherProject")
            other_runtime = GameRuntime(other)
            copied_save = other.resolve("Saves/slot_01.save.json")
            copied_save.parent.mkdir(parents=True, exist_ok=True)
            copied_save.write_bytes(save_path.read_bytes())
            with self.assertRaises(ValueError):
                other_runtime.load_game("slot_01")
            other_runtime.shutdown()

    def test_save_game_rejects_unsafe_slot_names(self):
        with tempfile.TemporaryDirectory() as directory:
            runtime = GameRuntime(self.make_project(Path(directory)))
            runtime.initialize()
            for slot in ("../escape", "", "contains spaces", "x" * 49):
                with self.assertRaises(ValueError):
                    runtime.save_game(slot)
            runtime.shutdown()

    def test_run_cleans_up_callbacks_when_system_start_fails(self):
        class FailingSystem(RuntimeSystem):
            name = "failing"
            def start(self):
                raise RuntimeError("startup failure")

        with tempfile.TemporaryDirectory() as directory:
            runtime = GameRuntime(self.make_project(Path(directory)))
            events = []
            runtime.register_system(FailingSystem())
            runtime.add_shutdown_callback(lambda: events.append("shutdown callback"))
            with self.assertRaisesRegex(RuntimeError, "startup failure"):
                runtime.run(max_frames=1)
            self.assertEqual(events, ["shutdown callback"])
            self.assertEqual(runtime.state, RuntimeState.STOPPED)

    def test_zero_frame_run_shuts_down_without_advancing(self):
        with tempfile.TemporaryDirectory() as directory:
            runtime = GameRuntime(self.make_project(Path(directory)))
            stats = runtime.run(max_frames=0)
            self.assertEqual(stats.frame_count, 0)
            self.assertEqual(stats.simulation_steps, 0)
            self.assertEqual(runtime.state, RuntimeState.STOPPED)

    def test_boolean_timing_values_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            project_path = self.make_project(Path(directory))
            with self.assertRaises(ValueError):
                GameRuntime(project_path, fixed_delta=True)
            with self.assertRaises(ValueError):
                GameRuntime(project_path, max_frame_delta=True)

    def test_invalid_time_and_lifecycle_transitions_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            runtime = GameRuntime(self.make_project(Path(directory)))
            with self.assertRaises(RuntimeError):
                runtime.step(0.1)
            runtime.initialize()
            runtime.start()
            with self.assertRaises(ValueError):
                runtime.step(float("nan"))
            runtime.shutdown()


if __name__ == "__main__":
    unittest.main()
