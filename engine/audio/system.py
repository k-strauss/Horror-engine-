"""Lecture audio, bus, spatialisation 3D et musique pour HORROR ENGINE."""
from __future__ import annotations

import logging
from pathlib import Path
import wave

import pygame

from engine.core.system import EngineSystem
from engine.math import Vector3
from engine.scene import AudioSourceComponent, SceneSystem
from .dsp import apply_echo_pcm16

LOGGER = logging.getLogger("horror_engine.audio")


class AudioSystem(EngineSystem):
    """Pilote les AudioSourceComponent et expose une API de musique/one-shot."""

    name = "audio"
    priority = 150

    def __init__(self, scene_system: SceneSystem, listener_provider=None,
                 master_volume: float = 1.0, sfx_volume: float = 1.0,
                 ambience_volume: float = 1.0, music_volume: float = 0.8) -> None:
        if not isinstance(scene_system, SceneSystem):
            raise TypeError("AudioSystem attend un SceneSystem.")
        self.scene_system = scene_system
        self.listener_provider = listener_provider
        self.master_volume = self._volume(master_volume, "volume principal")
        self.bus_volumes = {
            "SFX": self._volume(sfx_volume, "volume SFX"),
            "AMBIANCE": self._volume(ambience_volume, "volume ambiance"),
        }
        self.music_volume = self._volume(music_volume, "volume musique")
        self.available = False
        self.engine = None
        self._sounds: dict[tuple[str, float, int], pygame.mixer.Sound] = {}
        self._channels: dict[int, tuple[pygame.mixer.Channel, str, bool, float, int]] = {}
        self._finished_sources: set[int] = {}
        self._logged_errors: set[str] = set()
        self._music_path: str | None = None

    @staticmethod
    def _volume(value: float, label: str) -> float:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(f"{label} doit être numérique.")
        result = float(value)
        if not 0.0 <= result <= 1.0:
            raise ValueError(f"{label} doit être compris entre 0 et 1.")
        return result

    def initialize(self, engine) -> None:
        self.engine = engine
        try:
            if pygame.mixer.get_init() is None:
                pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
            pygame.mixer.set_num_channels(max(32, pygame.mixer.get_num_channels()))
            pygame.mixer.set_reserved(1)
            self.available = True
            LOGGER.info("Audio initialisé : %s", pygame.mixer.get_init())
        except pygame.error as error:
            self.available = False
            LOGGER.warning("Audio indisponible ; le moteur continue sans son : %s", error)

    def _load_sound(self, component: AudioSourceComponent) -> pygame.mixer.Sound | None:
        path = Path(component.sound_path).expanduser()
        if not component.sound_path or not path.is_file():
            self._log_once(f"missing:{component.sound_path}", "Fichier audio introuvable : %s", component.sound_path)
            return None
        key = (str(path.resolve()), component.echo_amount, component.echo_delay_ms)
        if key in self._sounds:
            return self._sounds[key]
        try:
            sound = pygame.mixer.Sound(str(path))
            if component.echo_amount > 0.0 and path.suffix.lower() == ".wav":
                try:
                    with wave.open(str(path), "rb") as wav:
                        if (wav.getsampwidth() == 2 and wav.getcomptype() == "NONE"
                                and wav.getnchannels() == 2 and wav.getframerate() == 44100):
                            echoed = apply_echo_pcm16(
                                wav.readframes(wav.getnframes()), wav.getnchannels(),
                                wav.getframerate(), component.echo_delay_ms,
                                component.echo_amount,
                            )
                            sound = pygame.mixer.Sound(buffer=echoed)
                except (wave.Error, OSError, ValueError) as error:
                    self._log_once(f"echo:{path}", "Écho ignoré pour %s : %s", str(path), error)
            self._sounds[key] = sound
            return sound
        except (pygame.error, OSError) as error:
            self._log_once(f"load:{path}", "Impossible de charger %s : %s", str(path), error)
            return None

    def _log_once(self, key: str, message: str, *args) -> None:
        if key not in self._logged_errors:
            self._logged_errors.add(key)
            LOGGER.warning(message, *args)

    def _listener(self):
        if self.listener_provider is None:
            return Vector3.ZERO, Vector3.RIGHT
        listener = self.listener_provider()
        return listener.position, listener.right

    def _spatial_volume(self, component: AudioSourceComponent, listener_position: Vector3,
                        listener_right: Vector3) -> tuple[float, float]:
        base = component.volume * self.master_volume * self.bus_volumes[component.bus]
        if not component.spatial or component.game_object is None:
            return base, base
        offset = component.game_object.world_position - listener_position
        distance = offset.length()
        if distance >= component.max_distance:
            return 0.0, 0.0
        if distance <= component.min_distance:
            attenuation = 1.0
        else:
            ratio = (distance - component.min_distance) / (component.max_distance - component.min_distance)
            attenuation = (1.0 - ratio) ** 2
        pan = max(-1.0, min(1.0, offset.normalized().dot(listener_right))) if distance > 1e-6 else 0.0
        return base * attenuation * (1.0 - max(0.0, pan)), base * attenuation * (1.0 + min(0.0, pan))

    def update(self, delta_time: float) -> None:
        if not self.available:
            return
        listener_position, listener_right = self._listener()
        active_ids: set[int] = set()
        for obj in self.scene_system.active_scene.iter_objects():
            for component in obj.components:
                if not isinstance(component, AudioSourceComponent):
                    continue
                key = id(component)
                active_ids.add(key)
                current = self._channels.get(key)
                if not component.enabled or not obj.active or not component.sound_path:
                    if current is not None:
                        current[0].stop()
                        self._channels.pop(key, None)
                    self._finished_sources.pop(key, None)
                    continue
                signature_changed = current is not None and (
                    current[1] != component.sound_path or current[2] != component.loop
                    or current[3] != component.echo_amount or current[4] != component.echo_delay_ms
                )
                if signature_changed:
                    current[0].stop()
                    self._channels.pop(key, None)
                    self._finished_sources.pop(key, None)
                    current = None
                signature = (component.sound_path, component.loop, component.echo_amount, component.echo_delay_ms)
                if self._finished_sources.get(key) == signature:
                    continue
                self._finished_sources.pop(key, None)
                if current is None:
                    sound = self._load_sound(component)
                    if sound is None:
                        continue
                    channel = pygame.mixer.find_channel()
                    if channel is None:
                        self._log_once("channels-full", "Aucun canal audio libre ; augmentez le nombre de canaux.")
                        continue
                    channel.play(sound, loops=-1 if component.loop else 0)
                    self._channels[key] = (channel, component.sound_path, component.loop, component.echo_amount, component.echo_delay_ms)
                    current = self._channels[key]
                if current is not None:
                    left, right = self._spatial_volume(component, listener_position, listener_right)
                    current[0].set_volume(left, right)
                    if not current[0].get_busy():
                        self._channels.pop(key, None)
                        if not component.loop:
                            self._finished_sources[key] = signature
        for key in tuple(self._channels):
            if key not in active_ids:
                self._channels[key][0].stop()
                self._channels.pop(key, None)
        self._finished_sources = {key: value for key, value in self._finished_sources.items() if key in active_ids}

    def play_one_shot(self, path: str, volume: float = 1.0,
                      position: Vector3 | None = None) -> bool:
        """Joue un son ponctuel ; position=None signifie son non spatialisé."""
        if not self.available:
            return False
        volume = self._volume(volume, "volume du son")
        try:
            sound = pygame.mixer.Sound(str(Path(path).expanduser()))
            channel = pygame.mixer.find_channel()
            if channel is None:
                return False
            channel.play(sound)
            gain = volume * self.master_volume * self.bus_volumes["SFX"]
            if position is not None and self.listener_provider is not None:
                listener_position, right = self._listener()
                offset = position - listener_position
                distance = offset.length()
                gain *= 1.0 / (1.0 + 0.12 * distance * distance)
                pan = max(-1.0, min(1.0, offset.normalized().dot(right))) if distance > 1e-6 else 0.0
                channel.set_volume(gain * (1.0 - max(0.0, pan)), gain * (1.0 + min(0.0, pan)))
            else:
                channel.set_volume(gain)
            return True
        except (pygame.error, OSError) as error:
            self._log_once(f"oneshot:{path}", "Lecture ponctuelle impossible (%s) : %s", path, error)
            return False

    def play_music(self, path: str, volume: float | None = None, loops: int = -1) -> bool:
        """Lance une musique de fond via le canal musique dédié de Pygame."""
        if not self.available:
            return False
        if not isinstance(loops, int) or isinstance(loops, bool) or loops < -1:
            raise ValueError("loops doit être un entier supérieur ou égal à -1.")
        gain = self.music_volume if volume is None else self._volume(volume, "volume musique")
        try:
            pygame.mixer.music.load(str(Path(path).expanduser()))
            pygame.mixer.music.set_volume(gain * self.master_volume)
            pygame.mixer.music.play(loops=loops)
            self._music_path = str(path)
            return True
        except (pygame.error, OSError) as error:
            self._log_once(f"music:{path}", "Lecture de musique impossible (%s) : %s", path, error)
            return False

    def stop_music(self) -> None:
        if self.available:
            try:
                pygame.mixer.music.stop()
            except pygame.error as error:
                self._log_once("music-stop", "Arrêt du canal musique ignoré : %s", error)
        self._music_path = None

    def set_master_volume(self, value: float) -> None:
        self.master_volume = self._volume(value, "volume principal")
        if self.available and self._music_path is not None:
            pygame.mixer.music.set_volume(self.music_volume * self.master_volume)

    def set_music_volume(self, value: float) -> None:
        self.music_volume = self._volume(value, "volume musique")
        if self.available and self._music_path is not None:
            pygame.mixer.music.set_volume(self.music_volume * self.master_volume)

    def set_bus_volume(self, bus: str, value: float) -> None:
        if bus not in self.bus_volumes:
            raise ValueError(f"Bus audio inconnu : {bus!r}.")
        self.bus_volumes[bus] = self._volume(value, f"volume {bus}")

    def shutdown(self) -> None:
        for channel, *_ in self._channels.values():
            channel.stop()
        self._channels.clear()
        self._finished_sources.clear()
        if self.available:
            self.stop_music()
        self._sounds.clear()
        self.available = False
        self.engine = None
