"""Tests des objets et prefabs créés depuis l'éditeur."""

import unittest

from engine.editor.object_factory import OBJECT_TYPES, create_editor_object
from engine.geometry import MeshComponent
from engine.math import Vector3
from engine.scene import DirectionalLightComponent, PointLightComponent, Scene, SceneSerializer


class EditorObjectFactoryTests(unittest.TestCase):
    def test_every_creation_type_returns_a_valid_scene_object(self):
        for index, kind in enumerate(OBJECT_TYPES, start=1):
            with self.subTest(kind=kind):
                obj = create_editor_object(kind, index)
                self.assertTrue(obj.name)
                self.assertIsNone(obj.parent)
                self.assertTrue(obj.transform.position.x >= 0)
                self.assertTrue(obj.transform.position.z >= 0)
                meshes = [
                    component
                    for item in (obj, *obj.children)
                    for component in item.components
                    if isinstance(component, MeshComponent)
                ]
                if kind == "light":
                    self.assertIsNotNone(obj.get_component(PointLightComponent))
                elif kind == "directional_light":
                    self.assertIsNotNone(obj.get_component(DirectionalLightComponent))
                else:
                    self.assertTrue(meshes, f"{kind} doit contenir au moins un maillage")

    def test_compound_prefabs_have_expected_hierarchy(self):
        door = create_editor_object("door")
        monster = create_editor_object("monster")
        self.assertGreaterEqual(len(door.children), 4)
        self.assertGreaterEqual(len(monster.children), 6)
        self.assertTrue(any("Tête" in child.name for child in monster.children))

    def test_created_objects_round_trip_through_scene_serializer(self):
        scene = Scene("Test prefabs")
        for index, kind in enumerate(OBJECT_TYPES, start=1):
            scene.add_object(create_editor_object(kind, index))
        restored = SceneSerializer.from_dict(SceneSerializer.to_dict(scene))
        self.assertEqual(len(tuple(restored.iter_objects())), len(tuple(scene.iter_objects())))
        self.assertEqual(
            [obj.name for obj in restored.root_objects],
            [obj.name for obj in scene.root_objects],
        )

    def test_unknown_type_and_invalid_index_are_rejected(self):
        with self.assertRaises(ValueError):
            create_editor_object("dragon")
        with self.assertRaises(ValueError):
            create_editor_object("cube", -1)
        with self.assertRaises(ValueError):
            create_editor_object("cube", True)


if __name__ == "__main__":
    unittest.main()
