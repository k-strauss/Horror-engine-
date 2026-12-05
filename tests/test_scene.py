"""Tests de non-régression des scènes, objets et composants."""
import unittest
from engine.math import Transform, Vector3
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

    def test_scene_rejects_duplicate_ids(self):
        scene=Scene()
        scene.add_object(GameObject("A",object_id="same"))
        with self.assertRaises(ValueError): scene.add_object(GameObject("B",object_id="same"))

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

if __name__=="__main__": unittest.main()
