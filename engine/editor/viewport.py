"""Système de viewport : caméra d'édition et rendu de la scène active."""

from __future__ import annotations

import pygame
from OpenGL.GL import GL_DEPTH_TEST, glEnable

from engine.core.system import EngineSystem
from engine.geometry import MeshComponent
from engine.math import Vector3
from engine.renderer import MeshRenderer
from engine.scene import SceneSystem
from .camera import EditorCamera


class ViewportSystem(EngineSystem):
    """Affiche la scène active et pilote la caméra de l'éditeur."""

    name = "viewport"
    priority = 200

    def __init__(
        self,
        scene_system: SceneSystem,
        camera: EditorCamera | None = None,
        renderer: MeshRenderer | None = None,
    ) -> None:
        if not isinstance(scene_system, SceneSystem):
            raise TypeError("ViewportSystem attend un SceneSystem.")
        self.scene_system = scene_system
        self.camera = camera or EditorCamera()
        self.renderer = renderer or MeshRenderer()
        self.engine = None
        self._orbiting = False

    def initialize(self, engine) -> None:
        self.engine = engine
        glEnable(GL_DEPTH_TEST)
        self.renderer.initialize()

    def handle_event(self, event) -> None:
        if event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 2:
                self._orbiting = True
            elif event.button == 4:
                self.camera.zoom(1.0)
            elif event.button == 5:
                self.camera.zoom(-1.0)
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 2:
            self._orbiting = False
        elif event.type == pygame.MOUSEMOTION and self._orbiting:
            delta_x, delta_y = getattr(event, "rel", (0, 0))
            self.camera.orbit(delta_x, delta_y)
        elif event.type == pygame.MOUSEWHEEL:
            self.camera.zoom(float(event.y))

    def update(self, delta_time: float) -> None:
        if not self.engine:
            return
        keys = pygame.key.get_pressed()
        horizontal = float(keys[pygame.K_d]) - float(keys[pygame.K_a])
        forward = float(keys[pygame.K_w]) - float(keys[pygame.K_s])
        vertical = float(keys[pygame.K_e]) - float(keys[pygame.K_q])
        if horizontal or forward or vertical:
            self.camera.move(horizontal, forward, vertical, delta_time)

    def render(self) -> None:
        if not self.engine:
            return
        width, height = self.engine.window_size
        width, height = max(1, width), max(1, height)
        view = self.camera.view_matrix()
        projection = self.camera.projection_matrix(width, height)
        self.renderer.render_grid(view, projection)

        def draw_branch(game_object) -> None:
            if not game_object.active:
                return
            component = game_object.get_component(MeshComponent)
            if component is not None and component.enabled:
                self.renderer.draw(
                    component.mesh, game_object.world_matrix(), view, projection
                )
            for child in tuple(game_object.children):
                draw_branch(child)

        for root in self.scene_system.active_scene.root_objects:
            draw_branch(root)

    def shutdown(self) -> None:
        # Les ressources OpenGL doivent être supprimées avant la destruction du contexte.
        if self.engine and self.engine.initialized:
            self.renderer.shutdown()
        self.engine = None
        self._orbiting = False
