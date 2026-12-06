"""API publique du gameplay, chargée à la demande pour éviter les imports circulaires."""
from importlib import import_module

_EXPORTS = {
    "FirstPersonCamera": (".camera", "FirstPersonCamera"),
    "InteractableComponent": (".components", "InteractableComponent"),
    "PlayerControllerComponent": (".components", "PlayerControllerComponent"),
    "HealthComponent": (".ai_components", "HealthComponent"),
    "MonsterAIComponent": (".ai_components", "MonsterAIComponent"),
    "NavigationGrid": (".navigation", "NavigationGrid"),
    "NavigationWorld": (".navigation_world", "NavigationWorld"),
    "NavigationSurfaceComponent": (".navigation_world", "NavigationSurfaceComponent"),
    "NavigationObstacleComponent": (".navigation_world", "NavigationObstacleComponent"),
    "NavigationLinkComponent": (".navigation_world", "NavigationLinkComponent"),
    "InventoryComponent": (".inventory", "InventoryComponent"),
    "ItemPickupComponent": (".inventory", "ItemPickupComponent"),
    "LockedDoorComponent": (".inventory", "LockedDoorComponent"),
    "HorrorLightFlickerComponent": (".horror", "HorrorLightFlickerComponent"),
    "HorrorDirectorSystem": (".horror", "HorrorDirectorSystem"),
    "BehaviorTree": (".behavior_tree", "BehaviorTree"),
    "NodeStatus": (".behavior_tree", "NodeStatus"),
    "ConditionNode": (".behavior_tree", "ConditionNode"),
    "ActionNode": (".behavior_tree", "ActionNode"),
    "SequenceNode": (".behavior_tree", "SequenceNode"),
    "SelectorNode": (".behavior_tree", "SelectorNode"),
}

__all__ = list(_EXPORTS)


def __getattr__(name):
    """Importe les composants uniquement lorsqu'ils sont demandés."""
    try:
        module_name, attribute = _EXPORTS[name]
    except KeyError as error:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}") from error
    value = getattr(import_module(module_name, __name__), attribute)
    globals()[name] = value
    return value


def __dir__():
    return sorted(set(globals()) | set(__all__))
