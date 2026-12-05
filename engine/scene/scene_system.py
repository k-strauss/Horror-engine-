"""Système moteur gérant la scène actuellement ouverte."""
from __future__ import annotations
from engine.core.system import EngineSystem
from .scene import Scene

class SceneSystem(EngineSystem):
    name = "scene"
    priority = 100

    def __init__(self, initial_scene: Scene | None = None):
        self.active_scene = initial_scene or Scene("Scene principale")

    def set_active_scene(self, scene: Scene) -> None:
        if not isinstance(scene, Scene):
            raise TypeError("La scène active doit être une instance de Scene.")
        self.active_scene = scene

    def update(self, delta_time: float) -> None:
        self.active_scene.update(delta_time)
