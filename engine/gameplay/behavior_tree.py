"""Nœuds réutilisables de Behavior Tree pour les agents du moteur."""
from __future__ import annotations

from enum import Enum
from typing import Callable, MutableMapping, Sequence


class NodeStatus(Enum):
    SUCCESS = "success"
    FAILURE = "failure"
    RUNNING = "running"


class BehaviorNode:
    def tick(self, context: MutableMapping[str, object]) -> NodeStatus:
        raise NotImplementedError


class ConditionNode(BehaviorNode):
    def __init__(self, predicate: Callable[[MutableMapping[str, object]], bool]) -> None:
        if not callable(predicate):
            raise TypeError("ConditionNode attend un prédicat callable.")
        self.predicate = predicate

    def tick(self, context: MutableMapping[str, object]) -> NodeStatus:
        return NodeStatus.SUCCESS if self.predicate(context) else NodeStatus.FAILURE


class ActionNode(BehaviorNode):
    def __init__(self, action: Callable[[MutableMapping[str, object]], NodeStatus | bool | None]) -> None:
        if not callable(action):
            raise TypeError("ActionNode attend une action callable.")
        self.action = action

    def tick(self, context: MutableMapping[str, object]) -> NodeStatus:
        result = self.action(context)
        if isinstance(result, NodeStatus):
            return result
        return NodeStatus.FAILURE if result is False else NodeStatus.SUCCESS


class CompositeNode(BehaviorNode):
    def __init__(self, children: Sequence[BehaviorNode]) -> None:
        self.children = tuple(children)
        if not self.children or any(not isinstance(node, BehaviorNode) for node in self.children):
            raise ValueError("Un nœud composite exige des enfants BehaviorNode non vides.")


class SequenceNode(CompositeNode):
    """Réussit si tous les enfants réussissent ; s'interrompt sur RUNNING/FAILURE."""
    def tick(self, context: MutableMapping[str, object]) -> NodeStatus:
        for child in self.children:
            status = child.tick(context)
            if status is not NodeStatus.SUCCESS:
                return status
        return NodeStatus.SUCCESS


class SelectorNode(CompositeNode):
    """Réussit dès qu'un enfant réussit ; s'interrompt sur RUNNING."""
    def tick(self, context: MutableMapping[str, object]) -> NodeStatus:
        for child in self.children:
            status = child.tick(context)
            if status is NodeStatus.RUNNING:
                return status
            if status is NodeStatus.SUCCESS:
                return NodeStatus.SUCCESS
        return NodeStatus.FAILURE


class BehaviorTree:
    def __init__(self, root: BehaviorNode) -> None:
        if not isinstance(root, BehaviorNode):
            raise TypeError("BehaviorTree attend un nœud racine.")
        self.root = root

    def tick(self, context: MutableMapping[str, object]) -> NodeStatus:
        return self.root.tick(context)
