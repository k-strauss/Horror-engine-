"""Scène contenant les objets racines et leur hiérarchie."""
from __future__ import annotations
from uuid import uuid4
from .game_object import GameObject

class Scene:
    def __init__(self, name: str = "Scene", scene_id: str | None = None):
        name = str(name).strip()
        if not name:
            raise ValueError("Le nom d'une scène ne peut pas être vide.")
        self.id = scene_id or str(uuid4())
        self.name = name
        self._roots: list[GameObject] = []

    @property
    def root_objects(self) -> tuple[GameObject, ...]:
        return tuple(self._roots)

    def iter_objects(self):
        def walk(obj):
            yield obj
            for child in tuple(obj.children):
                yield from walk(child)
        for root in tuple(self._roots):
            yield from walk(root)

    def add_object(self, game_object: GameObject) -> GameObject:
        if not isinstance(game_object, GameObject):
            raise TypeError("Une scène ne peut contenir que des GameObject.")
        if game_object.parent is not None:
            raise ValueError("Ajoutez à la scène un objet racine, pas un enfant.")
        if game_object in self._roots:
            raise ValueError("Cet objet est déjà présent dans la scène.")
        incoming=list(self._walk_subtree(game_object))
        incoming_ids=[item.id for item in incoming]
        if len(incoming_ids)!=len(set(incoming_ids)):
            raise ValueError("La hiérarchie contient des identifiants d'objet dupliqués.")
        existing_ids={item.id for item in self.iter_objects()}
        if existing_ids.intersection(incoming_ids):
            raise ValueError("Un identifiant d'objet existe déjà dans cette scène.")
        self._roots.append(game_object)
        return game_object

    @staticmethod
    def _walk_subtree(root):
        yield root
        for child in tuple(root.children):
            yield from Scene._walk_subtree(child)

    def remove_object(self, game_object: GameObject, recursive: bool = True) -> bool:
        if game_object not in self._roots:
            if game_object.parent is not None:
                return game_object.parent.remove_child(game_object)
            return False
        self._roots.remove(game_object)
        for child in tuple(game_object.children):
            game_object.remove_child(child)
            if not recursive:
                self._roots.append(child)
        return True

    def find_by_id(self, object_id: str) -> GameObject | None:
        return next((item for item in self.iter_objects() if item.id == object_id), None)

    def find_by_name(self, name: str) -> tuple[GameObject, ...]:
        return tuple(item for item in self.iter_objects() if item.name == name)

    def update(self, delta_time: float) -> None:
        for obj in tuple(self._roots):
            obj.update(delta_time)
