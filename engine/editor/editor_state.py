"""État partagé de sélection et outils de transformation de l'éditeur."""
from __future__ import annotations

from engine.math import Quaternion, Vector3
from engine.scene import GameObject, SceneSystem
from .selection_manager import SelectionManager


class EditorState:
    """Centralise la sélection multiple et le mode de gizmo."""

    MODES = ("Déplacer", "Tourner", "Échelle")

    def __init__(self, scene_system: SceneSystem) -> None:
        if not isinstance(scene_system, SceneSystem):
            raise TypeError("EditorState attend un SceneSystem.")
        self.scene_system = scene_system
        self.selection = SelectionManager(scene_system)
        self.mode = "Déplacer"
        self.axis = "XYZ"
        self.coordinate_space = "Monde"
        self.snap_enabled = False
        self.snap_translate = 0.25
        self.snap_rotate_degrees = 15.0
        self.snap_scale = 0.1
        self.shadows_enabled = True
        self.point_shadows_enabled = True
        self.environment_enabled = True
        self.environment_intensity = 0.35
        self.environment_path = ""
        self.environment_status = "Environnement procédural actif"
        self.environment_reload_requested = False

    @property
    def selected(self) -> GameObject | None:
        """Compatibilité : renvoie l'objet principal de la sélection."""
        return self.selection.primary

    @selected.setter
    def selected(self, game_object: GameObject | None) -> None:
        self.selection.select(game_object)

    @property
    def selected_objects(self) -> tuple[GameObject, ...]:
        return self.selection.objects

    def is_selected(self, game_object: GameObject) -> bool:
        return self.selection.is_selected(game_object)

    def is_selected_or_child(self, game_object: GameObject) -> bool:
        return self.selection.contains_selected_ancestor(game_object)

    def select(
        self,
        game_object: GameObject | None,
        *,
        additive: bool = False,
        toggle: bool = False,
    ) -> None:
        self.selection.select(game_object, additive=additive, toggle=toggle)

    def clear_selection(self) -> None:
        self.selection.clear()

    def set_mode(self, mode: str) -> None:
        if mode not in self.MODES:
            raise ValueError(f"Mode de transformation inconnu : {mode}")
        self.mode = mode

    def set_axis(self, axis: str) -> None:
        if axis not in ("X", "Y", "Z", "XYZ"):
            raise ValueError("L'axe doit être X, Y, Z ou XYZ.")
        self.axis = axis

    def set_coordinate_space(self, coordinate_space: str) -> None:
        if coordinate_space not in ("Local", "Monde"):
            raise ValueError("Le repère doit être Local ou Monde.")
        self.coordinate_space = coordinate_space

    def set_snap_enabled(self, enabled: bool) -> None:
        self.snap_enabled = bool(enabled)

    def set_shadows_enabled(self, enabled: bool) -> None:
        self.shadows_enabled = bool(enabled)

    def set_point_shadows_enabled(self, enabled: bool) -> None:
        self.point_shadows_enabled = bool(enabled)

    def set_environment_enabled(self, enabled: bool) -> None:
        self.environment_enabled = bool(enabled)

    def set_environment_intensity(self, intensity: float) -> None:
        value = float(intensity)
        if not 0.0 <= value <= 5.0:
            raise ValueError("L'intensité de l'environnement doit être entre 0 et 5.")
        self.environment_intensity = value

    def request_environment_reload(self) -> None:
        self.environment_reload_requested = True

    def nudge(self, direction: int, amount: float = 0.25) -> bool:
        """Ajuste l'objet principal ; les autres restent sélectionnés."""
        obj = self.selected
        if obj is None:
            return False
        delta = float(amount) * (1 if direction >= 0 else -1)
        transform = obj.transform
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
        self.selection.validate()
