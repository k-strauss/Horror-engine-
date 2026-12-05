"""Gestion centralisée de la sélection simple et multiple de la scène."""

from __future__ import annotations

from engine.scene import GameObject, SceneSystem


class SelectionManager:
    """Conserve une sélection ordonnée et un objet principal pour l'inspecteur."""

    def __init__(self, scene_system: SceneSystem) -> None:
        if not isinstance(scene_system, SceneSystem):
            raise TypeError("SelectionManager attend un SceneSystem.")
        self.scene_system = scene_system
        self._selected: list[GameObject] = []

    @property
    def objects(self) -> tuple[GameObject, ...]:
        """Objets sélectionnés, dans l'ordre de sélection."""
        return tuple(self._selected)

    @property
    def primary(self) -> GameObject | None:
        """Dernier objet sélectionné, utilisé comme cible principale."""
        return self._selected[-1] if self._selected else None

    @property
    def count(self) -> int:
        return len(self._selected)

    def is_selected(self, game_object: GameObject) -> bool:
        return any(item is game_object for item in self._selected)

    def select(
        self,
        game_object: GameObject | None,
        *,
        additive: bool = False,
        toggle: bool = False,
    ) -> None:
        """Sélectionne un objet ; Ctrl peut ajouter ou retirer sans vider le groupe."""
        if game_object is None:
            if not additive:
                self.clear()
            return
        if not isinstance(game_object, GameObject):
            raise TypeError("La sélection attend un GameObject ou None.")
        if self.scene_system.active_scene.find_by_id(game_object.id) is not game_object:
            raise ValueError("L'objet sélectionné doit appartenir à la scène active.")

        existing_index = next(
            (index for index, item in enumerate(self._selected) if item is game_object),
            None,
        )
        if toggle and existing_index is not None:
            self._selected.pop(existing_index)
            return
        if existing_index is not None:
            if not additive:
                self._selected[:] = [game_object]
            return
        if not additive:
            self._selected.clear()
        self._selected.append(game_object)

    def select_many(self, game_objects) -> None:
        """Remplace la sélection par une liste validée sans doublons."""
        selected: list[GameObject] = []
        scene = self.scene_system.active_scene
        for game_object in game_objects:
            if not isinstance(game_object, GameObject):
                raise TypeError("Tous les éléments doivent être des GameObject.")
            if scene.find_by_id(game_object.id) is not game_object:
                raise ValueError("Tous les objets doivent appartenir à la scène active.")
            if not any(item is game_object for item in selected):
                selected.append(game_object)
        self._selected = selected

    def deselect(self, game_object: GameObject) -> bool:
        """Retire un objet du groupe ; renvoie False s'il n'était pas sélectionné."""
        for index, item in enumerate(self._selected):
            if item is game_object:
                self._selected.pop(index)
                return True
        return False

    def clear(self) -> None:
        self._selected.clear()

    def validate(self) -> None:
        """Retire les objets supprimés ou devenus étrangers à la scène active."""
        scene = self.scene_system.active_scene
        self._selected = [
            item for item in self._selected
            if scene.find_by_id(item.id) is item
        ]

    def contains_selected_ancestor(self, game_object: GameObject) -> bool:
        """Indique si l'objet ou l'un de ses parents est sélectionné."""
        current: GameObject | None = game_object
        while current is not None:
            if self.is_selected(current):
                return True
            current = current.parent
        return False
