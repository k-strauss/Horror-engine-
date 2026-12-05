"""Tests de non-régression des scènes, objets et composants."""
import unittest
from engine.math import Transform, Vector3, Quaternion
from engine.scene import Component, GameObject, Scene, SceneSystem

class Counter(Component):
    def __init__(self):
        super().__init__()
        self.elapsed = 0.0
        self.attached = False
    def on_attach(self, game_object):
        self.attached = True
    def update(self, delta_time):
        self.elapsed += delta_time

class SceneTests(unittest.TestCase):
    def test_scene_add_find_and_remove(self):
        scene=Scene("Laboratoire")
        obj=GameObject("Porte")
        scene.add_object(obj)
        self.assertIs(scene.find_by_id(obj.id),obj)
        self.assertEqual(scene.find_by_name("Porte"),(obj,))
        self.assertTrue(scene.remove_object(obj))
        self.assertIsNone(scene.find_by_id(obj.id))

    def test_hierarchy_and_world_position(self):
        parent=GameObject("Parent",Transform(position=Vector3(10,0,0)))
        child=GameObject("Enfant",Transform(position=Vector3(0,2,0)))
        parent.add_child(child)
        self.assertEqual(child.world_position,Vector3(10,2,0))
        self.assertIs(child.parent,parent)
        self.assertTrue(parent.remove_child(child))
        self.assertEqual(child.world_position,Vector3(0,2,0))

    def test_hierarchy_rejects_cycles(self):
        a,b,c=GameObject("A"),GameObject("B"),GameObject("C")
        a.add_child(b); b.add_child(c)
        with self.assertRaises(ValueError): c.add_child(a)

    def test_scene_rejects_duplicate_ids_in_tree(self):
        scene=Scene()
        root=GameObject("Root",object_id="root")
        root.add_child(GameObject("Child",object_id="same"))
        scene.add_object(root)
        other=GameObject("Other",object_id="other")
        other.add_child(GameObject("Duplicate",object_id="same"))
        with self.assertRaises(ValueError): scene.add_object(other)

    def test_components_attach_update_and_detach(self):
        obj=GameObject()
        component=obj.add_component(Counter())
        self.assertTrue(component.attached)
        obj.update(0.25)
        self.assertAlmostEqual(component.elapsed,0.25)
        self.assertTrue(obj.remove_component(Counter))
        self.assertIsNone(component.game_object)

    def test_inactive_object_skips_children_and_components(self):
        parent=GameObject(); child=GameObject()
        counter=child.add_component(Counter())
        parent.add_child(child); parent.active=False
        parent.update(1.0)
        self.assertEqual(counter.elapsed,0.0)

    def test_scene_system_updates_active_scene(self):
        scene=Scene()
        obj=GameObject()
        counter=obj.add_component(Counter())
        scene.add_object(obj)
        system=SceneSystem(scene)
        system.update(0.5)
        self.assertAlmostEqual(counter.elapsed,0.5)

    def test_keep_world_transform_when_reparenting(self):
        first=GameObject("A",Transform(position=Vector3(5,0,0)))
        second=GameObject("B",Transform(position=Vector3(10,0,0)))
        child=GameObject("Child",Transform(position=Vector3(2,0,0)))
        first.add_child(child)
        before=child.world_position
        second.add_child(child,keep_world_transform=True)
        self.assertTrue(child.world_position.almost_equal(before))

    def test_remove_root_without_recursive_promotes_children(self):
        scene=Scene()
        root=GameObject("Root")
        child=GameObject("Child")
        root.add_child(child); scene.add_object(root)
        self.assertTrue(scene.remove_object(root,recursive=False))
        self.assertEqual(scene.root_objects,(child,))
        self.assertIsNone(child.parent)

    def test_transform_matrix_round_trip(self):
        original=Transform(Vector3(2,3,4),Quaternion.from_axis_angle(Vector3.UP,0.7),Vector3(2,3,4))
        restored=Transform.from_matrix(original.matrix())
        self.assertTrue(restored.position.almost_equal(original.position))
        self.assertTrue(restored.scale.almost_equal(original.scale))
        self.assertTrue(restored.rotation.rotate_vector(Vector3.FORWARD).almost_equal(original.rotation.rotate_vector(Vector3.FORWARD)))

if __name__ == "__main__":
    unittest.main()
