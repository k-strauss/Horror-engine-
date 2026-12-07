"""Tests de sauvegarde, chargement et validation des scènes."""
import json
import tempfile
import unittest
from pathlib import Path

from engine.geometry import MeshComponent, create_cube, create_plane
from engine.material import Material
from engine.math import Quaternion, Transform, Vector3
from engine.scene import AudioSourceComponent, BoxColliderComponent, DirectionalLightComponent, GameObject, PointLightComponent, RigidBodyComponent, Scene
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

    def test_mesh_asset_guid_round_trip_and_validation(self):
        scene = Scene("Asset GUID")
        obj = GameObject("Mur")
        obj.add_component(MeshComponent(create_cube(), asset_guid="00000000-0000-0000-0000-000000000001", source_mesh_index=2, primitive_index=1))
        scene.add_object(obj)
        data = SceneSerializer.to_dict(scene)
        component = data["scene"]["objects"][0]["components"][0]
        self.assertEqual(component["asset_guid"], "00000000-0000-0000-0000-000000000001")
        self.assertEqual((component["source_mesh_index"], component["primitive_index"]), (2, 1))
        restored = SceneSerializer.from_dict(data)
        restored_component = restored.find_by_name("Mur")[0].get_component(MeshComponent)
        self.assertEqual(restored_component.asset_guid, "00000000-0000-0000-0000-000000000001")
        self.assertEqual((restored_component.source_mesh_index, restored_component.primitive_index), (2, 1))
        component["asset_guid"] = "../outside"
        with self.assertRaises(ValueError):
            SceneSerializer.from_dict(data)

    def test_texture_and_audio_asset_guids_round_trip(self):
        texture_guid = "00000000-0000-0000-0000-000000000011"
        sound_guid = "00000000-0000-0000-0000-000000000012"
        scene = Scene("Ressources GUID")
        obj = GameObject("Lampe")
        material = Material(texture_path="Assets/Textures/metal.png", texture_guid=texture_guid)
        obj.add_component(MeshComponent(create_cube(), material))
        obj.add_component(AudioSourceComponent("Assets/Audio/hum.wav", sound_guid=sound_guid))
        scene.add_object(obj)

        payload = SceneSerializer.to_dict(scene)
        self.assertEqual(payload["version"], 10)
        mesh_data, audio_data = payload["scene"]["objects"][0]["components"]
        self.assertEqual(mesh_data["material"]["texture_guid"], texture_guid)
        self.assertEqual(audio_data["sound_guid"], sound_guid)

        restored = SceneSerializer.from_dict(payload)
        restored_obj = restored.find_by_name("Lampe")[0]
        self.assertEqual(restored_obj.get_component(MeshComponent).material.texture_guid, texture_guid)
        self.assertEqual(restored_obj.get_component(AudioSourceComponent).sound_guid, sound_guid)

    def test_version_nine_scene_remains_compatible_without_resource_guids(self):
        scene = Scene("Compatibilité v9")
        obj = GameObject("Ressources")
        obj.add_component(MeshComponent(create_cube(), Material(texture_path="old.png")))
        obj.add_component(AudioSourceComponent("old.wav"))
        scene.add_object(obj)
        payload = SceneSerializer.to_dict(scene)
        payload["version"] = 9
        payload["scene"]["objects"][0]["components"][0]["material"].pop("texture_guid")
        payload["scene"]["objects"][0]["components"][1].pop("sound_guid")
        restored = SceneSerializer.from_dict(payload)
        restored_obj = restored.find_by_name("Ressources")[0]
        self.assertIsNone(restored_obj.get_component(MeshComponent).material.texture_guid)
        self.assertIsNone(restored_obj.get_component(AudioSourceComponent).sound_guid)

    def test_horror_flicker_component_round_trip(self):
        from engine.gameplay.horror import HorrorLightFlickerComponent
        scene = Scene("Lumière instable")
        lamp = GameObject("Lampe")
        lamp.add_component(PointLightComponent(intensity=12.0))
        lamp.add_component(HorrorLightFlickerComponent(strength=0.55, frequency=9.0, seed=42))
        scene.add_object(lamp)
        data = SceneSerializer.to_dict(scene)
        self.assertEqual(data["version"], 10)
        restored = SceneSerializer.from_dict(data)
        flicker = restored.find_by_name("Lampe")[0].get_component(HorrorLightFlickerComponent)
        self.assertEqual((flicker.strength, flicker.frequency, flicker.seed), (0.55, 9.0, 42))

    def test_round_trip_preserves_material_and_light_components(self):
        scene = Scene("Éclairage PBR")
        mesh_object = GameObject("Métal")
        material = Material(
            base_color=(0.25, 0.4, 0.8), metallic=0.85, roughness=0.22,
            emissive=(0.01, 0.02, 0.03), texture_path="assets/textures/metal.png",
            uv_tiling=(2.0, 3.0),
        )
        mesh_object.add_component(MeshComponent(create_cube(), material))
        scene.add_object(mesh_object)
        point = GameObject("Lampe", Transform(position=Vector3(1, 2, 3)))
        point.add_component(PointLightComponent((1.0, 0.2, 0.1), 35.0, 14.0))
        scene.add_object(point)
        sun = GameObject("Lune")
        sun.add_component(DirectionalLightComponent(Vector3(0, -1, 0), (0.4, 0.5, 0.8), 0.7))
        scene.add_object(sun)

        data = SceneSerializer.to_dict(scene)
        self.assertEqual(data["version"], 10)
        restored = SceneSerializer.from_dict(data)
        restored_material = restored.find_by_name("Métal")[0].get_component(MeshComponent).material
        self.assertEqual(restored_material, material)
        self.assertEqual(restored.find_by_name("Lampe")[0].get_component(PointLightComponent).range, 14.0)
        self.assertEqual(restored.find_by_name("Lune")[0].get_component(DirectionalLightComponent).color, (0.4, 0.5, 0.8))

    def test_audio_source_round_trip_and_nested_audio_component(self):
        scene = Scene("Audio")
        root = GameObject("Couloir")
        source = AudioSourceComponent(
            "assets/audio/ambiance.wav", volume=0.65, loop=True, spatial=True,
            min_distance=2.0, max_distance=32.0, bus="AMBIANCE",
            echo_amount=0.35, echo_delay_ms=240,
        )
        root.add_component(source)
        child = GameObject("Haut-parleur")
        child.add_component(AudioSourceComponent("assets/audio/porte.wav", spatial=False))
        root.add_child(child)
        scene.add_object(root)
        data = SceneSerializer.to_dict(scene)
        self.assertEqual(data["version"], 10)
        restored = SceneSerializer.from_dict(data)
        restored_source = restored.find_by_name("Couloir")[0].get_component(AudioSourceComponent)
        self.assertEqual(restored_source.sound_path, source.sound_path)
        self.assertEqual(restored_source.volume, 0.65)
        self.assertTrue(restored_source.loop)
        self.assertEqual(restored_source.bus, "AMBIANCE")
        self.assertEqual(restored_source.echo_delay_ms, 240)
        self.assertFalse(restored.find_by_name("Haut-parleur")[0].get_component(AudioSourceComponent).spatial)

    def test_version_two_scenes_remain_supported(self):
        data = SceneSerializer.to_dict(self.make_scene())
        data["version"] = 2
        loaded = SceneSerializer.from_dict(data)
        self.assertEqual(loaded.name, "Laboratoire abandonné")

    def test_version_one_scenes_load_with_default_material(self):
        data = SceneSerializer.to_dict(self.make_scene())
        data["version"] = 1
        for obj in data["scene"]["objects"]:
            for component in obj["components"]:
                component.pop("material", None)
        loaded = SceneSerializer.from_dict(data)
        material = loaded.find_by_id("root-id").get_component(MeshComponent).material
        self.assertEqual(material, Material())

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


    def test_physics_components_round_trip(self):
        scene = Scene("Physique")
        crate = GameObject("Caisse", Transform(position=Vector3(1, 2, 3)))
        crate.add_component(BoxColliderComponent(
            Vector3(2, 3, 4), offset=Vector3(0, 0.5, 0), is_trigger=True
        ))
        crate.add_component(RigidBodyComponent(
            mass=4.5, use_gravity=False, is_kinematic=True,
            restitution=0.8, friction=0.25, linear_damping=0.4,
            velocity=Vector3(1, 2, 3),
        ))
        scene.add_object(crate)
        data = SceneSerializer.to_dict(scene)
        self.assertEqual(data["version"], 10)
        restored = SceneSerializer.from_dict(data)
        result = restored.find_by_name("Caisse")[0]
        collider = result.get_component(BoxColliderComponent)
        body = result.get_component(RigidBodyComponent)
        self.assertEqual(collider.size, Vector3(2, 3, 4))
        self.assertEqual(collider.offset, Vector3(0, 0.5, 0))
        self.assertTrue(collider.is_trigger)
        self.assertEqual(body.mass, 4.5)
        self.assertFalse(body.use_gravity)
        self.assertTrue(body.is_kinematic)
        self.assertEqual(body.velocity, Vector3(1, 2, 3))

    def test_version_three_audio_scenes_remain_supported(self):
        scene = Scene("Audio v3")
        obj = GameObject("Source")
        obj.add_component(AudioSourceComponent("ambiance.wav"))
        scene.add_object(obj)
        data = SceneSerializer.to_dict(scene)
        data["version"] = 3
        restored = SceneSerializer.from_dict(data)
        self.assertEqual(
            restored.find_by_name("Source")[0].get_component(AudioSourceComponent).sound_path,
            "ambiance.wav",
        )

 
    def test_player_and_interactable_components_round_trip(self):
        from engine.gameplay.components import InteractableComponent, PlayerControllerComponent

        scene = Scene("Gameplay")
        player = GameObject("Joueur", Transform(position=Vector3(0, 1, 4)))
        player.add_component(PlayerControllerComponent(
            walk_speed=6.0, sprint_multiplier=2.0, jump_speed=6.5,
            eye_height=0.8, mouse_sensitivity=0.003, field_of_view=82.0,
            interaction_distance=3.5,
        ))
        scene.add_object(player)
        door = GameObject("Porte")
        door.add_component(InteractableComponent(
            "Ouvrir", max_distance=3.0, action="toggle_door", open_angle_degrees=105.0
        ))
        door.get_component(InteractableComponent).interact()
        scene.add_object(door)

        data = SceneSerializer.to_dict(scene)
        self.assertEqual(data["version"], 10)
        restored = SceneSerializer.from_dict(data)
        restored_player = restored.find_by_name("Joueur")[0].get_component(PlayerControllerComponent)
        self.assertEqual(restored_player.walk_speed, 6.0)
        self.assertEqual(restored_player.sprint_multiplier, 2.0)
        self.assertEqual(restored_player.interaction_distance, 3.5)
        restored_door = restored.find_by_name("Porte")[0].get_component(InteractableComponent)
        self.assertTrue(restored_door.is_open)
        self.assertAlmostEqual(restored.find_by_name("Porte")[0].transform.rotation.y, door.transform.rotation.y)

    def test_monster_ai_and_health_components_round_trip(self):
        from engine.gameplay import HealthComponent, MonsterAIComponent
        scene = Scene("IA")
        monster = GameObject("Monstre")
        monster.add_component(MonsterAIComponent(
            walk_speed=2.5, chase_speed=5.0, sight_range=22.0,
            field_of_view=130.0, hearing_range=18.0, attack_damage=24.0,
            patrol_points=[Vector3(1, 0, 2), Vector3(3, 0, 4)],
        ))
        monster.add_component(HealthComponent(150.0, 120.0))
        scene.add_object(monster)
        data = SceneSerializer.to_dict(scene)
        self.assertEqual(data["version"], 10)
        restored = SceneSerializer.from_dict(data)
        result = restored.find_by_name("Monstre")[0]
        ai = result.get_component(MonsterAIComponent)
        health = result.get_component(HealthComponent)
        self.assertEqual(ai.chase_speed, 5.0)
        self.assertEqual(ai.patrol_points, [Vector3(1, 0, 2), Vector3(3, 0, 4)])
        self.assertEqual(health.maximum, 150.0)
        self.assertEqual(health.current, 120.0)

    def test_version_five_gameplay_scenes_remain_supported(self):
        data = SceneSerializer.to_dict(self.make_scene())
        data["version"] = 5
        restored = SceneSerializer.from_dict(data)
        self.assertEqual(restored.name, "Laboratoire abandonné")

    def test_inventory_pickup_and_locked_door_round_trip(self):
        from engine.gameplay.inventory import InventoryComponent, ItemPickupComponent, LockedDoorComponent
        from engine.gameplay.components import InteractableComponent
        scene = Scene("Inventaire")
        player = GameObject("Joueur")
        inventory = player.add_component(InventoryComponent(8, 50))
        inventory.add_item("cle_labo", 2)
        scene.add_object(player)
        key = GameObject("Clé")
        key.add_component(ItemPickupComponent("cle_labo", "Clé du laboratoire", 3))
        scene.add_object(key)
        door = GameObject("Porte")
        door.add_component(InteractableComponent("Ouvrir", action="toggle_door"))
        door.add_component(LockedDoorComponent("cle_labo", consume_key=True))
        scene.add_object(door)
        data = SceneSerializer.to_dict(scene)
        self.assertEqual(data["version"], 10)
        restored = SceneSerializer.from_dict(data)
        self.assertEqual(restored.find_by_name("Joueur")[0].get_component(InventoryComponent).count("cle_labo"), 2)
        self.assertEqual(restored.find_by_name("Clé")[0].get_component(ItemPickupComponent).quantity, 3)
        lock = restored.find_by_name("Porte")[0].get_component(LockedDoorComponent)
        self.assertTrue(lock.locked)
        self.assertTrue(lock.consume_key)

    def test_version_seven_scenes_remain_supported(self):
        data = SceneSerializer.to_dict(self.make_scene())
        data["version"] = 7
        restored = SceneSerializer.from_dict(data)
        self.assertEqual(restored.name, "Laboratoire abandonné")

    def test_version_six_scenes_remain_supported(self):
        data = SceneSerializer.to_dict(self.make_scene())
        data["version"] = 6
        restored = SceneSerializer.from_dict(data)
        self.assertEqual(restored.name, "Laboratoire abandonné")

    def test_version_four_physics_scenes_remain_supported(self):
        scene = Scene("Physique v4")
        crate = GameObject("Caisse")
        crate.add_component(BoxColliderComponent(Vector3(2, 2, 2)))
        crate.add_component(RigidBodyComponent(mass=3.0))
        scene.add_object(crate)
        data = SceneSerializer.to_dict(scene)
        data["version"] = 4
        restored = SceneSerializer.from_dict(data)
        self.assertEqual(restored.find_by_name("Caisse")[0].get_component(RigidBodyComponent).mass, 3.0)

if __name__ == "__main__":
    unittest.main()
