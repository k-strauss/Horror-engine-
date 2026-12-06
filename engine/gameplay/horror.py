"""Direction artistique runtime pour les jeux d'horreur."""
from __future__ import annotations

import math
from engine.core.system import EngineSystem
from engine.scene.component import Component


class HorrorLightFlickerComponent(Component):
    """Flicker déterministe piloté par la tension du directeur d'horreur."""

    def __init__(self, strength: float = 0.28, frequency: float = 7.0, seed: int = 1) -> None:
        super().__init__()
        self.strength = self._number(strength, "force de scintillement", 0.0, 1.0)
        self.frequency = self._number(frequency, "fréquence", 0.1, 60.0)
        if isinstance(seed, bool) or not isinstance(seed, int) or not 0 <= seed <= 2_147_483_647:
            raise ValueError("La graine de scintillement doit être un entier positif.")
        self.seed = seed

    @staticmethod
    def _number(value: float, label: str, minimum: float, maximum: float) -> float:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(f"{label} doit être numérique.")
        result = float(value)
        if not math.isfinite(result) or not minimum <= result <= maximum:
            raise ValueError(f"{label} doit être compris entre {minimum} et {maximum}.")
        return result


class HorrorDirectorSystem(EngineSystem):
    """Calcule une tension de scène lissée et module les lampes d'horreur.

    Le système ne modifie pas les paramètres de gameplay : il fournit une
    valeur normalisée (0..1) aux systèmes audio/UI et pilote uniquement les
    PointLightComponent associés à HorrorLightFlickerComponent.
    """

    name = "horror_director"
    priority = 190

    def __init__(self, scene_system, ai_system=None, rise_speed: float = 2.8,
                 release_speed: float = 0.65, renderer=None, audio_system=None) -> None:
        from engine.scene import SceneSystem
        if not isinstance(scene_system, SceneSystem):
            raise TypeError("HorrorDirectorSystem attend un SceneSystem.")
        self.scene_system = scene_system
        self.ai_system = ai_system
        self.renderer = renderer
        self.audio_system = audio_system
        self._base_music_volume = getattr(audio_system, "music_volume", None)
        self._base_ambience_volume = (
            audio_system.bus_volumes.get("AMBIANCE")
            if hasattr(audio_system, "bus_volumes") else None
        )
        self._base_fog = None
        if renderer is not None and all(hasattr(renderer, name) for name in ("fog_start", "fog_end", "fog_color")):
            self._base_fog = (float(renderer.fog_start), float(renderer.fog_end), tuple(renderer.fog_color))
        self.rise_speed = HorrorLightFlickerComponent._number(rise_speed, "vitesse de montée", 0.01, 20.0)
        self.release_speed = HorrorLightFlickerComponent._number(release_speed, "vitesse de relâchement", 0.01, 20.0)
        self.tension = 0.0
        self.elapsed = 0.0
        self._base_intensities: dict[int, float] = {}

    def _target_tension(self) -> float:
        from engine.gameplay.ai_components import MonsterAIComponent
        from engine.gameplay.components import PlayerControllerComponent
        objects = tuple(self.scene_system.active_scene.iter_objects())
        player = next((obj for obj in objects if obj.active and obj.get_component(PlayerControllerComponent)), None)
        if player is None:
            return 0.0
        target = 0.0
        for monster in objects:
            if not monster.active:
                continue
            ai = monster.get_component(MonsterAIComponent)
            if ai is None or not ai.enabled:
                continue
            distance = (player.world_position - monster.world_position).length()
            proximity = max(0.0, 1.0 - distance / max(ai.sight_range, 0.5))
            state_weight = {
                "patrol": 0.08, "suspicion": 0.42, "search": 0.32,
                "chase": 0.82, "attack": 1.0,
            }.get(ai.state, 0.0)
            target = max(target, proximity * state_weight)
        if self.ai_system is not None:
            for position, loudness, remaining in getattr(self.ai_system, "noises", ()):
                if remaining > 0.0:
                    distance = (position - player.world_position).length()
                    target = max(target, loudness * max(0.0, 1.0 - distance / 24.0) * 0.28)
        return min(1.0, max(0.0, target))

    @staticmethod
    def _wave(time_value: float, seed: int, frequency: float) -> float:
        phase = seed * 12.9898
        smooth = (
            math.sin(time_value * frequency + phase) * 0.48
            + math.sin(time_value * frequency * 2.17 + phase * 0.73) * 0.24
            + math.sin(time_value * frequency * 0.37 + phase * 1.31) * 0.18
            + math.sin(time_value * frequency * 4.7 + phase * 0.19) * 0.10
        )
        return min(1.0, max(0.0, 0.5 + smooth * 0.5))

    def update(self, delta_time: float) -> None:
        dt = float(delta_time)
        if not math.isfinite(dt) or dt < 0.0:
            raise ValueError("delta_time doit être fini et positif ou nul.")
        if dt == 0.0:
            return
        dt = min(dt, 0.1)
        self.elapsed += dt
        target = self._target_tension()
        speed = self.rise_speed if target > self.tension else self.release_speed
        blend = 1.0 - math.exp(-speed * dt)
        self.tension += (target - self.tension) * blend
        if self.renderer is not None and self._base_fog is not None:
            base_start, base_end, base_color = self._base_fog
            fog_scale = 1.0 - 0.38 * self.tension
            self.renderer.fog_start = max(0.1, base_start * fog_scale)
            self.renderer.fog_end = max(self.renderer.fog_start + 0.5, base_end * (1.0 - 0.24 * self.tension))
            darkness = 1.0 - 0.34 * self.tension
            self.renderer.fog_color = tuple(max(0.0, channel * darkness) for channel in base_color)
        if self.audio_system is not None:
            if self._base_music_volume is not None and hasattr(self.audio_system, "set_music_volume"):
                self.audio_system.set_music_volume(self._base_music_volume * (1.0 - 0.22 * self.tension))
            if self._base_ambience_volume is not None and hasattr(self.audio_system, "set_bus_volume"):
                self.audio_system.set_bus_volume("AMBIANCE", min(1.0, self._base_ambience_volume * (1.0 + 0.18 * self.tension)))
        from engine.scene import PointLightComponent
        for obj in self.scene_system.active_scene.iter_objects():
            if not obj.active:
                continue
            light = obj.get_component(PointLightComponent)
            flicker = obj.get_component(HorrorLightFlickerComponent)
            if light is None or flicker is None or not flicker.enabled:
                continue
            key = id(light)
            base = self._base_intensities.setdefault(key, light.intensity)
            dynamic_strength = flicker.strength * (0.25 + 0.75 * self.tension)
            wave = self._wave(self.elapsed, flicker.seed, flicker.frequency)
            modulation = 1.0 - dynamic_strength * (1.0 - wave)
            light.intensity = max(0.0, base * modulation)

    def shutdown(self) -> None:
        from engine.scene import PointLightComponent
        for obj in self.scene_system.active_scene.iter_objects():
            light = obj.get_component(PointLightComponent)
            if light is not None and id(light) in self._base_intensities:
                light.intensity = self._base_intensities[id(light)]
        self._base_intensities.clear()
        if self.renderer is not None and self._base_fog is not None:
            self.renderer.fog_start, self.renderer.fog_end, self.renderer.fog_color = self._base_fog
        if self.audio_system is not None:
            if self._base_music_volume is not None and hasattr(self.audio_system, "set_music_volume"):
                self.audio_system.set_music_volume(self._base_music_volume)
            if self._base_ambience_volume is not None and hasattr(self.audio_system, "set_bus_volume"):
                self.audio_system.set_bus_volume("AMBIANCE", self._base_ambience_volume)
        self.tension = 0.0
        self.elapsed = 0.0
