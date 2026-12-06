"""Tests de l'inventaire, des objets ramassables et des portes verrouillées."""
import unittest
from types import SimpleNamespace
from engine.gameplay.inventory import InventoryComponent, ItemPickupComponent, LockedDoorComponent
from engine.gameplay.components import InteractableComponent
from engine.scene import GameObject
from engine.gameplay.components import PlayerControllerComponent
from engine.gameplay.system import PlayerControllerSystem
from engine.math import Vector3

class InventoryTests(unittest.TestCase):
    def test_stack_and_slot_limits(self):
        inv=InventoryComponent(max_slots=1,stack_limit=3)
        self.assertEqual(inv.add_item("cle",5),3)
        self.assertEqual(inv.count("cle"),3)
        self.assertEqual(inv.add_item("potion",1),0)
        self.assertTrue(inv.is_full)

    def test_same_item_can_use_multiple_stacks(self):
        inv=InventoryComponent(max_slots=2,stack_limit=3)
        self.assertEqual(inv.add_item("ammo",5),5)
        self.assertEqual(inv.count("ammo"),5)
        self.assertEqual(inv.used_slots,2)
        self.assertEqual(inv.add_item("ammo",2),1)
        self.assertEqual(inv.count("ammo"),6)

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

    def test_player_controller_picks_up_item_and_keeps_partial_remainder(self):
        class FakePhysics:
            def __init__(self, target): self.target=target
            def raycast(self, *args, **kwargs): return SimpleNamespace(game_object=self.target, distance=1.0)
        player=GameObject("Joueur")
        inventory=player.add_component(InventoryComponent(max_slots=1,stack_limit=2))
        pickup_obj=GameObject("Clé"); pickup=pickup_obj.add_component(ItemPickupComponent("key","Clé",3))
        controller=PlayerControllerSystem.__new__(PlayerControllerSystem)
        controller.play_mode=True; controller.player=player
        controller.controller=PlayerControllerComponent(); controller.inventory=inventory
        controller.camera=SimpleNamespace(position=Vector3.ZERO,forward=Vector3.FORWARD)
        controller.physics_system=FakePhysics(pickup_obj); controller.last_interaction=""
        self.assertTrue(controller.interact())
        self.assertEqual(inventory.count("key"),2)
        self.assertEqual(pickup.quantity,1)
        self.assertTrue(pickup_obj.active)
        inventory.max_slots=2
        self.assertTrue(controller.interact())
        self.assertEqual(inventory.count("key"),3)
        self.assertEqual(pickup.quantity,0)
        self.assertFalse(pickup_obj.active)

    def test_pickup_validation(self):
        pickup=ItemPickupComponent("key","Clé",2)
        self.assertEqual(pickup.quantity,2)
        with self.assertRaises(ValueError): ItemPickupComponent("bad id")
    def test_capacity_changes_cannot_invalidate_existing_items(self):
        inv = InventoryComponent(max_slots=2, stack_limit=3)
        inv.add_item("ammo", 4)
        with self.assertRaises(ValueError):
            inv.set_limits(max_slots=1)
        self.assertEqual(inv.max_slots, 2)
        inv.set_limits(stack_limit=4)
        self.assertEqual(inv.used_slots, 1)
        self.assertEqual(inv.count("ammo"), 4)

    def test_inventory_validation_rejects_corrupted_public_state(self):
        inv = InventoryComponent(max_slots=1, stack_limit=2)
        inv.items["bad id"] = 1
        with self.assertRaises(ValueError):
            inv.validate()

    def test_locked_door_does_not_consume_key_when_inventory_is_missing(self):
        lock = LockedDoorComponent("key", consume_key=True)
        door = GameObject("Porte")
        inter = door.add_component(InteractableComponent())
        self.assertEqual(lock.interact(None, inter), "La porte est verrouillée.")
        self.assertTrue(lock.locked)

    def test_capacity_changes_cannot_invalidate_existing_items(self):
        inv = InventoryComponent(max_slots=2, stack_limit=3)
        inv.add_item("ammo", 4)
        with self.assertRaises(ValueError):
            inv.set_limits(max_slots=1)
        self.assertEqual(inv.max_slots, 2)
        inv.set_limits(stack_limit=4)
        self.assertEqual(inv.used_slots, 1)
        self.assertEqual(inv.count("ammo"), 4)

    def test_inventory_validation_rejects_corrupted_public_state(self):
        inv = InventoryComponent(max_slots=1, stack_limit=2)
        inv.items["bad id"] = 1
        with self.assertRaises(ValueError):
            inv.validate()

    def test_locked_door_does_not_consume_key_when_inventory_is_missing(self):
        lock = LockedDoorComponent("key", consume_key=True)
        door = GameObject("Porte")
        inter = door.add_component(InteractableComponent())
        self.assertEqual(lock.interact(None, inter), "La porte est verrouillée.")
        self.assertTrue(lock.locked)

if __name__=="__main__": unittest.main()
