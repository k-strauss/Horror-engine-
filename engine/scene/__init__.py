"""API publique du système de scènes de HORROR ENGINE."""
from .component import Component
from .game_object import GameObject
from .scene import Scene
from .scene_system import SceneSystem
from .lights import DirectionalLightComponent, PointLightComponent
from .audio import AudioSourceComponent
from engine.physics import BoxColliderComponent, RigidBodyComponent
from engine.gameplay.components import InteractableComponent, PlayerControllerComponent
from engine.gameplay.inventory import InventoryComponent, ItemPickupComponent, LockedDoorComponent

def __getattr__(name):
    if name == "SceneSerializer":
        from .serialization import SceneSerializer
        return SceneSerializer
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = ["InteractableComponent", "PlayerControllerComponent", "InventoryComponent", "ItemPickupComponent", "LockedDoorComponent", "BoxColliderComponent", "RigidBodyComponent", "AudioSourceComponent", "Component", "DirectionalLightComponent", "GameObject", "PointLightComponent", "Scene", "SceneSerializer", "SceneSystem"]
