"""API publique légère du système de scènes.

Les composants spécialisés sont chargés à la demande afin que le Runtime headless
puisse importer la hiérarchie de scène sans initialiser les dépendances de l'éditeur.
"""
from importlib import import_module

_EXPORTS = {
    "Component": (".component", "Component"),
    "GameObject": (".game_object", "GameObject"),
    "Scene": (".scene", "Scene"),
    "SceneSystem": (".scene_system", "SceneSystem"),
    "DirectionalLightComponent": (".lights", "DirectionalLightComponent"),
    "PointLightComponent": (".lights", "PointLightComponent"),
    "AudioSourceComponent": (".audio", "AudioSourceComponent"),
    "BoxColliderComponent": ("engine.physics", "BoxColliderComponent"),
    "RigidBodyComponent": ("engine.physics", "RigidBodyComponent"),
    "InteractableComponent": ("engine.gameplay.components", "InteractableComponent"),
    "PlayerControllerComponent": ("engine.gameplay.components", "PlayerControllerComponent"),
    "InventoryComponent": ("engine.gameplay.inventory", "InventoryComponent"),
    "ItemPickupComponent": ("engine.gameplay.inventory", "ItemPickupComponent"),
    "LockedDoorComponent": ("engine.gameplay.inventory", "LockedDoorComponent"),
    "SceneSerializer": (".serialization", "SceneSerializer"),
}

__all__ = list(_EXPORTS)


def __getattr__(name: str):
    target = _EXPORTS.get(name)
    if target is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    module_name, attribute = target
    module = import_module(module_name, __name__) if module_name.startswith(".") else import_module(module_name)
    value = getattr(module, attribute)
    globals()[name] = value
    return value
