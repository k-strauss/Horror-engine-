"""Objet de scène avec composants et hiérarchie parent/enfants."""
from __future__ import annotations
from uuid import uuid4
from typing import TypeVar
from engine.math import Matrix4, Transform, Vector3
from .component import Component

TComponent = TypeVar("TComponent", bound=Component)

class GameObject:
    """Entité nommée possédant une transformation et des composants."""

    def __init__(self, name: str = "GameObject", transform: Transform | None = None, object_id: str | None = None):
        clean_name = str(name).strip()
        if not clean_name:
            raise ValueError("Le nom d'un GameObject ne peut pas être vide.")
        self.id = object_id or str(uuid4())
        self.name = clean_name
        self.transform = transform or Transform()
        self.active = True
        self.parent: GameObject | None = None
        self.children: list[GameObject] = []
        self._components: list[Component] = []

    @property
    def components(self) -> tuple[Component, ...]:
        return tuple(self._components)

    def add_component(self, component: TComponent) -> TComponent:
        if not isinstance(component, Component):
            raise TypeError("Un composant doit hériter de Component.")
        if component.game_object is not None:
            raise ValueError("Ce composant appartient déjà à un GameObject.")
        if any(type(existing) is type(component) for existing in self._components):
            raise ValueError(f"Le composant {type(component).__name__} est déjà présent.")
        component.game_object = self
        self._components.append(component)
        try:
            component.on_attach(self)
        except Exception:
            self._components.remove(component)
            component.game_object = None
            raise
        return component

    def get_component(self, component_type: type[TComponent]) -> TComponent | None:
        return next((item for item in self._components if isinstance(item, component_type)), None)

    def remove_component(self, component_type: type[Component]) -> bool:
        component = self.get_component(component_type)
        if component is None:
            return False
        component.on_detach()
        self._components.remove(component)
        component.game_object = None
        return True

    def add_child(self, child: GameObject, keep_world_transform: bool = False) -> None:
        if not isinstance(child, GameObject):
            raise TypeError("Un enfant doit être un GameObject.")
        if child is self or self._is_descendant_of(child):
            raise ValueError("Cette relation créerait une boucle dans la hiérarchie.")
        if child.parent is self:
            return
        old_world = child.world_matrix() if keep_world_transform else None
        if child.parent is not None:
            child.parent.remove_child(child)
        child.parent = self
        self.children.append(child)
        if old_world is not None:
            parent_inverse = self.world_matrix().inverse()
            child_local = parent_inverse @ old_world
            child.transform = Transform.from_matrix(child_local)

    def _is_descendant_of(self, candidate: GameObject) -> bool:
        current: GameObject | None = self
        while current is not None:
            if current is candidate:
                return True
            current = current.parent
        return False

    def remove_child(self, child: GameObject) -> bool:
        if child not in self.children:
            return False
        self.children.remove(child)
        child.parent = None
        return True

    def world_matrix(self) -> Matrix4:
        local = self.transform.matrix()
        return self.parent.world_matrix() @ local if self.parent else local

    @property
    def world_position(self) -> Vector3:
        return self.world_matrix().transform_point(Vector3.ZERO)

    def update(self, delta_time: float) -> None:
        if not self.active:
            return
        for component in tuple(self._components):
            if component.enabled:
                component.update(delta_time)
        for child in tuple(self.children):
            child.update(delta_time)
