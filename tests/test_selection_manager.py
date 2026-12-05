"""Tests du gestionnaire de sélection multiple."""

import unittest

from engine.editor.selection_manager import SelectionManager
from engine.math import Transform, Vector3
from engine.scene import GameObject, Scene, SceneSystem


class SelectionManagerTests(unittest.TestCase):
    def setUp(self):
        self.scene = Scene("Sélection")
        self.first = self.scene.add_object(GameObject("Premier", Transform(position=Vector3.ZERO)))
        self.second = self.scene.add_object(GameObject("Deuxième"))
        self.third = self.scene.add_object(GameObject("Troisième"))
        self.system = SceneSystem(self.scene)
        self.selection = SelectionManager(self.system)

    def test_select_replaces_previous_selection(self):
        self.selection.select(self.first)
        self.selection.select(self.second)
        self.assertEqual(self.selection.objects, (self.second,))
        self.assertIs(self.selection.primary, self.second)

    def test_additive_selection_keeps_previous_objects(self):
        self.selection.select(self.first)
        self.selection.select(self.second, additive=True)
        self.assertEqual(self.selection.objects, (self.first, self.second))
        self.assertEqual(self.selection.count, 2)

    def test_toggle_adds_and_removes_objects(self):
        self.selection.select(self.first, additive=True, toggle=True)
        self.selection.select(self.second, additive=True, toggle=True)
        self.assertEqual(self.selection.objects, (self.first, self.second))
        self.selection.select(self.first, additive=True, toggle=True)
        self.assertEqual(self.selection.objects, (self.second,))
        self.assertIs(self.selection.primary, self.second)

    def test_toggle_last_item_clears_primary(self):
        self.selection.select(self.first)
        self.selection.select(self.first, additive=True, toggle=True)
        self.assertEqual(self.selection.objects, ())
        self.assertIsNone(self.selection.primary)

    def test_select_none_clears_unless_additive(self):
        self.selection.select(self.first)
        self.selection.select(None, additive=True)
        self.assertIs(self.selection.primary, self.first)
        self.selection.select(None)
        self.assertEqual(self.selection.count, 0)

    def test_select_many_validates_and_removes_duplicates(self):
        self.selection.select_many((self.first, self.second, self.first))
        self.assertEqual(self.selection.objects, (self.first, self.second))
        with self.assertRaises(ValueError):
            self.selection.select_many((self.first, GameObject("Hors scène")))

    def test_foreign_object_is_rejected(self):
        with self.assertRaises(ValueError):
            self.selection.select(GameObject("Intrus"))

    def test_deselect_and_clear(self):
        self.selection.select_many((self.first, self.second))
        self.assertTrue(self.selection.deselect(self.first))
        self.assertFalse(self.selection.deselect(self.first))
        self.selection.clear()
        self.assertEqual(self.selection.objects, ())

    def test_validate_removes_objects_deleted_from_scene(self):
        self.selection.select_many((self.first, self.second))
        self.scene.remove_object(self.first)
        self.selection.validate()
        self.assertEqual(self.selection.objects, (self.second,))

    def test_selected_ancestor_covers_prefab_children(self):
        parent = GameObject("Prefab")
        child = GameObject("Pièce")
        parent.add_child(child)
        self.scene.add_object(parent)
        self.selection.select(parent)
        self.assertTrue(self.selection.contains_selected_ancestor(child))
        self.assertFalse(self.selection.contains_selected_ancestor(self.third))


if __name__ == "__main__":
    unittest.main()
