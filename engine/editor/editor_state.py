"""État partagé de sélection et outils de transformation de l'éditeur."""
from __future__ import annotations
from engine.math import Quaternion, Vector3
from engine.scene import GameObject, SceneSystem

class EditorState:
    """Centralise l'objet sélectionné et le mode de gizmo."""
    MODES = ("Déplacer", "Tourner", "Échelle")

    def __init__(self, scene_system: SceneSystem) -> None:
        if not isinstance(scene_system, SceneSystem):
            raise TypeError("EditorState attend un SceneSystem.")
        self.scene_system = scene_system
        self.selected: GameObject | None = None
        self.mode = "Déplacer"
        self.axis = "XYZ"

    def select(self, game_object: GameObject | None) -> None:
        if game_object is not None and self.scene_system.active_scene.find_by_id(game_object.id) is not game_object:
            raise ValueError("L'objet sélectionné doit appartenir à la scène active.")
        self.selected = game_object

    def set_mode(self, mode: str) -> None:
        if mode not in self.MODES:
            raise ValueError(f"Mode de transformation inconnu : {mode}")
        self.mode = mode

    def set_axis(self, axis: str) -> None:
        if axis not in ("X", "Y", "Z", "XYZ"):
            raise ValueError("L'axe doit être X, Y, Z ou XYZ.")
        self.axis = axis

    def nudge(self, direction: int, amount: float = 0.25) -> bool:
        """Déplace ou ajuste l'échelle de l'objet sur l'axe choisi."""
        if self.selected is None:
            return False
        delta = float(amount) * (1 if direction >= 0 else -1)
        transform = self.selected.transform
        if self.mode == "Déplacer":
            values = [transform.position.x, transform.position.y, transform.position.z]
            for index, axis in enumerate(("X", "Y", "Z")):
                if self.axis in (axis, "XYZ"):
                    values[index] += delta
            transform.position = Vector3(*values)
        elif self.mode == "Échelle":
            values = [transform.scale.x, transform.scale.y, transform.scale.z]
            for index, axis in enumerate(("X", "Y", "Z")):
                if self.axis in (axis, "XYZ"):
                    values[index] = max(0.01, values[index] + delta)
            transform.scale = Vector3(*values)
        elif self.mode == "Tourner":
            axes = {
                "X": Vector3.RIGHT,
                "Y": Vector3.UP,
                "Z": Vector3(0, 0, 1),
                "XYZ": Vector3(1, 1, 1).normalized(),
            }
            delta_rotation = Quaternion.from_axis_angle(axes[self.axis], delta)
            transform.rotation = (transform.rotation * delta_rotation).normalized()
        else:
            return False
        return True

    def validate_selection(self) -> None:
        if self.selected is not None and self.scene_system.active_scene.find_by_id(self.selected.id) is not self.selected:
            self.selected = None
