"""Tests de l'inventaire, des objets ramassables et des portes verrouillées."""
import unittest
from engine.gameplay.inventory import InventoryComponent, ItemPickupComponent, LockedDoorComponent
from engine.gameplay.components import InteractableComponent
from engine.scene import GameObject

class InventoryTests(unittest.TestCase):
    def test_stack_and_slot_limits(self):
        inv=InventoryComponent(max_slots=1,stack_limit=3)
        self.assertEqual(inv.add_item("cle",5),3)
        self.assertEqual(inv.count("cle"),3)
        self.assertEqual(inv.add_item("potion",1),0)
        self.assertTrue(inv.is_full)
    def test_remove_is_atomic(self):
        inv=InventoryComponent(); inv.add_item("cle",2)
        self.assertFalse(inv.remove_item("cle",3))
        self.assertEqual(inv.count("cle"),2)
        self.assertTrue(inv.remove_item("cle",1))
        self.assertEqual(inv.count("cle"),1)
    def test_invalid_identifiers_and_quantities(self):
        with self.assertRaises(ValueError): InventoryComponent().add_item("../key",1)
        with self.assertRaises(ValueError): InventoryComponent().add_item("key",0)
    def test_locked_door_requires_key_then_opens(self):
        inv=InventoryComponent(); door=GameObject("Porte")
        inter=door.add_component(InteractableComponent("Ouvrir",action="toggle_door"))
        lock=door.add_component(LockedDoorComponent("key"))
        self.assertEqual(lock.interact(inv,inter),"La porte est verrouillée.")
        inv.add_item("key")
        self.assertEqual(lock.interact(inv,inter),"La serrure s'ouvre.")
        self.assertFalse(lock.locked)
        self.assertEqual(lock.interact(inv,inter),"Porte ouverte")
        self.assertEqual(lock.interact(inv,inter),"Porte fermée")
    def test_consumable_key_is_consumed_once(self):
        inv=InventoryComponent(); inv.add_item("key")
        lock=LockedDoorComponent("key",consume_key=True)
        door=GameObject("Porte"); inter=door.add_component(InteractableComponent())
        self.assertEqual(lock.interact(inv,inter),"La serrure s'ouvre.")
        self.assertEqual(inv.count("key"),0)
    def test_pickup_validation(self):
        pickup=ItemPickupComponent("key","Clé",2)
        self.assertEqual(pickup.quantity,2)
        with self.assertRaises(ValueError): ItemPickupComponent("bad id")
if __name__=="__main__": unittest.main()
