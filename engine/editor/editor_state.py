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
        self.skybox_enabled = True
        self.fog_enabled = True
        self.fog_color = (0.035, 0.045, 0.065)
        self.fog_start = 8.0
        self.fog_end = 45.0
        self.particles_enabled = True
        self.particle_style = "Poussière"
        self.particle_count = 100
        self.postprocess_enabled = True
        self.vignette_intensity = 0.32
        self.film_grain_intensity = 0.035
        self.bloom_enabled = True
        self.bloom_intensity = 0.85
        self.volumetric_fog_enabled = True
        self.volumetric_fog_density = 0.035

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

    def set_skybox_enabled(self, enabled: bool) -> None:
        self.skybox_enabled = bool(enabled)

    def set_fog_enabled(self, enabled: bool) -> None:
        self.fog_enabled = bool(enabled)

    def set_fog_color(self, color) -> None:
        values = tuple(float(value) for value in color)
        if len(values) != 3 or any(not 0.0 <= value <= 1.0 for value in values):
            raise ValueError("La couleur du brouillard doit contenir trois valeurs entre 0 et 1.")
        self.fog_color = values

    def set_fog_range(self, start: float, end: float) -> None:
        start_value, end_value = float(start), float(end)
        if not (0.0 <= start_value < end_value <= 10000.0):
            raise ValueError("La portée du brouillard exige 0 <= début < fin <= 10000.")
        self.fog_start, self.fog_end = start_value, end_value

    def set_particles_enabled(self, enabled: bool) -> None:
        self.particles_enabled = bool(enabled)

    def set_particle_style(self, style: str) -> None:
        if style not in ("Poussière", "Fumée", "Braises"):
            raise ValueError("Style de particules inconnu.")
        self.particle_style = style

    def set_particle_count(self, count: int) -> None:
        if isinstance(count, bool) or not isinstance(count, int) or not 0 <= count <= 1000:
            raise ValueError("Le nombre de particules doit être entre 0 et 1000.")
        self.particle_count = count

    def set_postprocess_enabled(self, enabled: bool) -> None:
        self.postprocess_enabled = bool(enabled)

    def set_vignette_intensity(self, intensity: float) -> None:
        value = float(intensity)
        if not 0.0 <= value <= 1.0:
            raise ValueError("L'intensité du vignettage doit être entre 0 et 1.")
        self.vignette_intensity = value

    def set_film_grain_intensity(self, intensity: float) -> None:
        value = float(intensity)
        if not 0.0 <= value <= 0.25:
            raise ValueError("Le grain doit être entre 0 et 0,25.")
        self.film_grain_intensity = value

    def set_bloom_enabled(self, enabled: bool) -> None:
        self.bloom_enabled = bool(enabled)

    def set_bloom_intensity(self, intensity: float) -> None:
        value = float(intensity)
        if not 0.0 <= value <= 5.0:
            raise ValueError("L'intensité du bloom doit être entre 0 et 5.")
        self.bloom_intensity = value

    def set_volumetric_fog_enabled(self, enabled: bool) -> None:
        self.volumetric_fog_enabled = bool(enabled)

    def set_volumetric_fog_density(self, density: float) -> None:
        value = float(density)
        if not 0.0 <= value <= 2.0:
            raise ValueError("La densité volumétrique doit être entre 0 et 2.")
        self.volumetric_fog_density = value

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
