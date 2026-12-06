"""Vérifications supplémentaires des invariants de l'inventaire."""
import unittest

from engine.gameplay.inventory import InventoryComponent


class InventoryIntegrityTests(unittest.TestCase):
    def test_count_rejects_corrupted_public_inventory_state(self):
        inventory = InventoryComponent()
        inventory.items["bad id"] = 1
        with self.assertRaises(ValueError):
            inventory.count("bad id")

    def test_failed_limit_change_is_atomic(self):
        inventory = InventoryComponent(max_slots=2, stack_limit=3)
        inventory.add_item("ammo", 4)
        old_state = (inventory.max_slots, inventory.stack_limit, dict(inventory.items))
        with self.assertRaises(ValueError):
            inventory.set_limits(max_slots=1, stack_limit=1)
        self.assertEqual((inventory.max_slots, inventory.stack_limit, inventory.items), old_state)

    def test_count_and_remove_preserve_stack_integrity(self):
        inventory = InventoryComponent(max_slots=2, stack_limit=4)
        self.assertEqual(inventory.add_item("battery", 7), 7)
        self.assertEqual(inventory.count("battery"), 7)
        self.assertTrue(inventory.remove_item("battery", 3))
        self.assertEqual(inventory.count("battery"), 4)
        inventory.validate()


if __name__ == "__main__":
    unittest.main()
