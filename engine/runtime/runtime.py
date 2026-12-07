"""Boucle de jeu headless, cycle de vie et chargement de scènes.

Ce module ne crée aucun contexte graphique et n'importe ni pygame ni OpenGL.
Le rendu et les entrées natives seront branchés via des systèmes/adaptateurs dédiés.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, auto
import math
import logging
from pathlib import Path
import time
from typing import Callable

from engine.project import EngineProject, ProjectManager
from engine.assets import AssetDatabase, AssetResolver, AssetResolutionReport
from engine.scene import Scene
from .system import RuntimeSystem
from .system_manager import RuntimeSystemManager
from .savegame import SaveGameStore


LOGGER = logging.getLogger("horror_engine.runtime")


class RuntimeState(Enum):
    CREATED = auto()
    INITIALIZED = auto()
    RUNNING = auto()
    STOPPING = auto()
    STOPPED = auto()
    FAILED = auto()


@dataclass(frozen=True, slots=True)
class RuntimeStats:
    frame_count: int
    simulation_steps: int
    elapsed_seconds: float
    dropped_time_seconds: float


class GameRuntime:
    """Runtime déterministe à pas fixe, utilisable en serveur/headless ou avec renderer."""

    def __init__(
        self,
        project: EngineProject | str | Path,
        *,
        fixed_delta: float = 1.0 / 60.0,
        max_frame_delta: float = 0.25,
        max_substeps: int = 8,
    ) -> None:
        if isinstance(fixed_delta, bool) or not isinstance(fixed_delta, (int, float)) or not math.isfinite(fixed_delta) or fixed_delta <= 0:
            raise ValueError("fixed_delta doit être un nombre fini positif.")
        if isinstance(max_frame_delta, bool) or not isinstance(max_frame_delta, (int, float)) or not math.isfinite(max_frame_delta) or max_frame_delta <= 0:
            raise ValueError("max_frame_delta doit être un nombre fini positif.")
        if isinstance(max_substeps, bool) or not isinstance(max_substeps, int) or max_substeps < 1:
            raise ValueError("max_substeps doit être un entier positif.")
        self.project = project if isinstance(project, EngineProject) else ProjectManager.open(project)
        self.fixed_delta = float(fixed_delta)
        self.max_frame_delta = float(max_frame_delta)
        self.max_substeps = max_substeps
        self.state = RuntimeState.CREATED
        self.scene: Scene | None = None
        self.systems = RuntimeSystemManager()
        self.saves = SaveGameStore(self.project)
        self.asset_database: AssetDatabase | None = None
        self.asset_resolver: AssetResolver | None = None
        self.asset_resolution_report = AssetResolutionReport(0, ())
        self._accumulator = 0.0
        self._frame_count = 0
        self._simulation_steps = 0
        self._elapsed = 0.0
        self._dropped_time = 0.0
        self._update_callbacks: list[Callable[[float], None]] = []
        self._shutdown_callbacks: list[Callable[[], None]] = []

    def register_system(self, system: RuntimeSystem) -> None:
        self.systems.register(system)

    @property
    def stats(self) -> RuntimeStats:
        return RuntimeStats(
            self._frame_count, self._simulation_steps,
            self._elapsed, self._dropped_time,
        )

    def add_update_callback(self, callback: Callable[[float], None]) -> None:
        if self.state not in (RuntimeState.CREATED, RuntimeState.INITIALIZED):
            raise RuntimeError("Les callbacks ne peuvent être ajoutés qu'avant le démarrage.")
        if not callable(callback):
            raise TypeError("Le callback doit être appelable.")
        self._update_callbacks.append(callback)

    def add_shutdown_callback(self, callback: Callable[[], None]) -> None:
        if self.state not in (RuntimeState.CREATED, RuntimeState.INITIALIZED):
            raise RuntimeError("Les callbacks ne peuvent être ajoutés qu'avant le démarrage.")
        if not callable(callback):
            raise TypeError("Le callback doit être appelable.")
        self._shutdown_callbacks.append(callback)

    def initialize(self, *, load_default_scene: bool = True) -> None:
        if self.state is RuntimeState.INITIALIZED:
            return
        if self.state is not RuntimeState.CREATED:
            raise RuntimeError(f"Initialisation impossible depuis l'état {self.state.name}.")
        try:
            if load_default_scene:
                self.load_scene(self.project.default_scene)
            self.systems.initialize(self)
            self.state = RuntimeState.INITIALIZED
        except Exception:
            self.state = RuntimeState.FAILED
            raise

    def load_scene(self, relative_path: str | Path) -> Scene:
        if self.state not in (RuntimeState.CREATED, RuntimeState.INITIALIZED):
            raise RuntimeError("Une scène ne peut être chargée qu'avant le démarrage.")
        path = self.project.resolve(relative_path)
        if not path.is_file():
            raise FileNotFoundError(f"Scène du projet introuvable : {path}")
        from engine.scene.serialization import SceneSerializer
        loaded = SceneSerializer.load(path)
        self._resolve_scene_assets(loaded)
        self.scene = loaded
        return loaded

    def _resolve_scene_assets(self, scene: Scene) -> AssetResolutionReport:
        # Indexer les ressources une fois par runtime ; un refresh explicite permet
        # de prendre en compte les imports/remplacements effectués après le chargement.
        if self.asset_database is None:
            self.asset_database = AssetDatabase(self.project.root)
            self.asset_database.scan()
            self.asset_resolver = AssetResolver(self.asset_database)
        assert self.asset_resolver is not None
        self.asset_resolution_report = self.asset_resolver.resolve_scene(scene)
        for issue in self.asset_resolution_report.unresolved:
            LOGGER.warning("Ressource de scène non résolue : %s", issue)
        return self.asset_resolution_report

    def refresh_assets(self) -> AssetResolutionReport:
        """Rescanne Assets et réessaie de résoudre les références de la scène courante."""
        if self.asset_database is None:
            self.asset_database = AssetDatabase(self.project.root)
            self.asset_resolver = AssetResolver(self.asset_database)
        self.asset_database.scan()
        assert self.asset_resolver is not None
        self.asset_resolver.invalidate()
        if self.scene is None:
            self.asset_resolution_report = AssetResolutionReport(0, ())
        else:
            self.asset_resolution_report = self.asset_resolver.resolve_scene(self.scene)
        for issue in self.asset_resolution_report.unresolved:
            LOGGER.warning("Ressource de scène non résolue : %s", issue)
        return self.asset_resolution_report

    def save_scene(self, relative_path: str | Path | None = None) -> Path:
        if self.scene is None:
            raise RuntimeError("Aucune scène n'est chargée.")
        destination = self.project.resolve(relative_path or self.project.default_scene)
        from engine.scene.serialization import SceneSerializer
        return SceneSerializer.save(self.scene, destination)

    def save_game(self, slot: str) -> Path:
        if self.scene is None:
            raise RuntimeError("Aucune scène n'est chargée.")
        return self.saves.save(slot, self.scene)

    def load_game(self, slot: str) -> Scene:
        if self.state not in (RuntimeState.CREATED, RuntimeState.INITIALIZED):
            raise RuntimeError("Une sauvegarde ne peut être chargée qu'avant le démarrage.")
        loaded = self.saves.load(slot)
        self.scene = loaded
        return loaded

    def start(self) -> None:
        if self.state is RuntimeState.CREATED:
            self.initialize()
        if self.state is not RuntimeState.INITIALIZED:
            raise RuntimeError(f"Démarrage impossible depuis l'état {self.state.name}.")
        if self.scene is None:
            raise RuntimeError("Le runtime ne peut démarrer sans scène.")
        try:
            self.systems.start()
            self.state = RuntimeState.RUNNING
        except Exception:
            self.state = RuntimeState.FAILED
            raise

    def step(self, frame_delta: float) -> int:
        """Avance un frame ; retourne le nombre de pas fixes exécutés."""
        if self.state is not RuntimeState.RUNNING:
            raise RuntimeError("step() exige un runtime en état RUNNING.")
        if isinstance(frame_delta, bool) or not isinstance(frame_delta, (int, float)):
            raise TypeError("frame_delta doit être numérique.")
        if not math.isfinite(frame_delta) or frame_delta < 0:
            raise ValueError("frame_delta doit être fini et positif ou nul.")
        accepted = min(float(frame_delta), self.max_frame_delta)
        self._dropped_time += max(0.0, float(frame_delta) - accepted)
        self._accumulator += accepted
        steps = 0
        try:
            while self._accumulator + 1e-12 >= self.fixed_delta and steps < self.max_substeps:
                assert self.scene is not None
                self.scene.update(self.fixed_delta)
                self.systems.fixed_update(self.fixed_delta)
                for callback in tuple(self._update_callbacks):
                    callback(self.fixed_delta)
                self._accumulator -= self.fixed_delta
                self._elapsed += self.fixed_delta
                self._simulation_steps += 1
                steps += 1
            if self._accumulator >= self.fixed_delta:
                retained = math.fmod(self._accumulator, self.fixed_delta)
                self._dropped_time += self._accumulator - retained
                self._accumulator = retained
            self.systems.update(accepted)
            self._frame_count += 1
            return steps
        except Exception:
            self.state = RuntimeState.FAILED
            raise

    def run(self, *, max_frames: int | None = None) -> RuntimeStats:
        """Boucle temps réel ; max_frames permet les exécutions automatisées."""
        if max_frames is not None and (
            isinstance(max_frames, bool) or not isinstance(max_frames, int) or max_frames < 0
        ):
            raise ValueError("max_frames doit être un entier positif ou nul.")
        try:
            self.start()
            if max_frames == 0:
                return self.stats
            previous = time.perf_counter()
            while self.state is RuntimeState.RUNNING:
                now = time.perf_counter()
                self.step(now - previous)
                previous = now
                if max_frames is not None and self._frame_count >= max_frames:
                    break
                # Évite une boucle brûlant 100% CPU quand le renderer n'est pas branché.
                time.sleep(min(self.fixed_delta * 0.25, 0.002))
            return self.stats
        except KeyboardInterrupt:
            return self.stats
        finally:
            # Aussi exécuté si start() échoue après une initialisation partielle.
            self.shutdown()

    def stop(self) -> None:
        if self.state in (RuntimeState.STOPPED, RuntimeState.STOPPING):
            return
        self.state = RuntimeState.STOPPING
        self.shutdown()

    def shutdown(self) -> None:
        if self.state is RuntimeState.STOPPED:
            return
        self.state = RuntimeState.STOPPING
        first_error: Exception | None = None
        try:
            self.systems.shutdown()
        except Exception as error:
            first_error = error
        for callback in reversed(self._shutdown_callbacks):
            try:
                callback()
            except Exception as error:
                if first_error is None:
                    first_error = error
        self._shutdown_callbacks.clear()
        self._update_callbacks.clear()
        self.state = RuntimeState.STOPPED if first_error is None else RuntimeState.FAILED
        if first_error is not None:
            raise first_error
