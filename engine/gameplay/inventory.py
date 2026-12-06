"""Inventaire, objets ramassables et portes verrouillées."""
from __future__ import annotations

import re

from engine.scene.component import Component

_ID = re.compile(r"^[a-zA-Z0-9_.-]{1,64}$")


def _item_id(value: str) -> str:
    value = str(value).strip()
    if not _ID.fullmatch(value):
        raise ValueError(
            "Identifiant invalide : utilisez 1 à 64 lettres, chiffres, point, tiret ou souligné."
        )
    return value


def _quantity(value, label="Quantité", maximum=99999):
    if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= maximum:
        raise ValueError(f"{label} doit être un entier entre 1 et {maximum}.")
    return value


class InventoryComponent(Component):
    """Inventaire en piles, limité par le nombre d'emplacements occupés."""

    def __init__(self, max_slots=12, stack_limit=99):
        super().__init__()
        self._max_slots = _quantity(max_slots, "Emplacements", 256)
        self._stack_limit = _quantity(stack_limit, "Taille de pile", 999)
        self.items: dict[str, int] = {}

    @property
    def max_slots(self):
        return self._max_slots

    @max_slots.setter
    def max_slots(self, value):
        self.set_limits(max_slots=value)

    @property
    def stack_limit(self):
        return self._stack_limit

    @stack_limit.setter
    def stack_limit(self, value):
        self.set_limits(stack_limit=value)

    @property
    def used_slots(self) -> int:
        return sum((amount + self._stack_limit - 1) // self._stack_limit
                   for amount in self.items.values())

    @property
    def is_full(self) -> bool:
        return self.used_slots >= self.max_slots

    def set_limits(self, max_slots=None, stack_limit=None) -> None:
        """Modifie les limites sans rendre l'inventaire existant invalide."""
        slots = self.max_slots if max_slots is None else _quantity(max_slots, "Emplacements", 256)
        stack = self.stack_limit if stack_limit is None else _quantity(stack_limit, "Taille de pile", 999)
        used = sum((amount + stack - 1) // stack for amount in self.items.values())
        if used > slots:
            raise ValueError("Les nouvelles limites ne peuvent pas rendre l'inventaire existant invalide.")
        self._max_slots, self._stack_limit = slots, stack

    def validate(self) -> None:
        """Vérifie l'intégrité de l'état, y compris après une modification externe."""
        _quantity(self.max_slots, "Emplacements", 256)
        _quantity(self.stack_limit, "Taille de pile", 999)
        if not isinstance(self.items, dict) or len(self.items) > 256:
            raise ValueError("Le contenu de l'inventaire est invalide.")
        for item_id, amount in self.items.items():
            _item_id(item_id)
            _quantity(amount)
        if self.used_slots > self.max_slots:
            raise ValueError("L'inventaire dépasse le nombre d'emplacements autorisé.")

    def count(self, item_id):
        self.validate()
        return self.items.get(_item_id(item_id), 0)

    def has_item(self, item_id, quantity=1):
        return self.count(item_id) >= _quantity(quantity)

    def add_item(self, item_id, quantity=1):
        self.validate()
        key = _item_id(item_id)
        quantity = _quantity(quantity)
        current = self.items.get(key, 0)
        free_slots = max(0, self.max_slots - self.used_slots)
        remainder = current % self.stack_limit
        room_in_last_stack = self._stack_limit - remainder if current and remainder else 0
        capacity = room_in_last_stack + free_slots * self._stack_limit
        added = min(quantity, capacity)
        if added:
            self.items[key] = current + added
        return added

    def remove_item(self, item_id, quantity=1):
        self.validate()
        key = _item_id(item_id)
        quantity = _quantity(quantity)
        current = self.items.get(key, 0)
        if current < quantity:
            return False
        if current == quantity:
            self.items.pop(key)
        else:
            self.items[key] = current - quantity
        return True


class ItemPickupComponent(Component):
    """Objet du monde récupérable en visant et en appuyant sur E."""

    def __init__(self, item_id, display_name=None, quantity=1):
        super().__init__()
        self.item_id = _item_id(item_id)
        self.display_name = (str(display_name or item_id).strip() or item_id)[:80]
        self.quantity = _quantity(quantity)


class LockedDoorComponent(Component):
    """Verrou à clé associé à un InteractableComponent de type porte."""

    def __init__(self, required_item_id, consume_key=False, locked=True,
                 locked_message="La porte est verrouillée.",
                 unlocked_message="La serrure s'ouvre."):
        super().__init__()
        self.required_item_id = _item_id(required_item_id)
        if not isinstance(consume_key, bool) or not isinstance(locked, bool):
            raise ValueError("consume_key et locked doivent être booléens.")
        self.consume_key, self.locked = consume_key, locked
        self.locked_message = str(locked_message)[:160]
        self.unlocked_message = str(unlocked_message)[:160]

    def interact(self, inventory, door_interactable):
        if self.locked:
            if inventory is None or not inventory.has_item(self.required_item_id):
                return self.locked_message
            if self.consume_key and not inventory.remove_item(self.required_item_id):
                return self.locked_message
            self.locked = False
            return self.unlocked_message
        return door_interactable.interact()
