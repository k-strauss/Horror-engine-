"""API publique légère du gameplay ; les systèmes restent importés explicitement."""
from .camera import FirstPersonCamera
from .components import InteractableComponent, PlayerControllerComponent
from .ai_components import HealthComponent, MonsterAIComponent
from .navigation import NavigationGrid
from .inventory import InventoryComponent, ItemPickupComponent, LockedDoorComponent

__all__ = [
    "FirstPersonCamera", "InteractableComponent", "PlayerControllerComponent",
    "HealthComponent", "MonsterAIComponent", "NavigationGrid",
    "InventoryComponent", "ItemPickupComponent", "LockedDoorComponent",
]
