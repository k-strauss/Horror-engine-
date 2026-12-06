"""Noyau de démarrage et boucle principale de HORROR ENGINE."""

from __future__ import annotations

import logging
import sys
import time
from typing import Optional

import pygame
from OpenGL.GL import (
    GL_COLOR_BUFFER_BIT,
    GL_DEPTH_BUFFER_BIT,
    GL_DEPTH_TEST,
    GL_LESS,
    GL_RENDERER,
    GL_VERSION,
    glClear,
    glClearColor,
    glEnable,
    glGetString,
    glViewport,
    glDepthFunc,
)

from .config import EngineConfig
from .events import EventBus
from .metrics import EngineMetrics
from .system import EngineSystem
from .system_manager import SystemManager

LOGGER = logging.getLogger("horror_engine")


class Engine:
    """Coordonne Pygame, OpenGL, le temps, les événements et les systèmes."""

    def __init__(self, config: Optional[EngineConfig] = None) -> None:
        self.config = config or EngineConfig()
        self.config.validate()
        self.screen: Optional[pygame.Surface] = None
        self.clock = pygame.time.Clock()
        self.running = False
        self.initialized = False
        self.delta_time = 0.0
        self.elapsed_time = 0.0
        self.fps = 0.0
        self.window_size = (self.config.width, self.config.height)
        self.opengl_version = "Inconnue"
        self.opengl_renderer = "Inconnu"
        self.events = EventBus()
        self.systems = SystemManager()
        self.metrics = EngineMetrics()

    def register_system(self, system: EngineSystem) -> None:
        """Enregistre un système avant initialize()/run()."""
        self.systems.register(system)

    def initialize(self) -> None:
        """Initialise SDL/Pygame, OpenGL puis les systèmes enregistrés."""
        if self.initialized:
            LOGGER.warning("Le moteur est déjà initialisé.")
            return

        try:
            pygame.init()
            pygame.display.init()
            pygame.display.gl_set_attribute(pygame.GL_DOUBLEBUFFER, 1)
            pygame.display.gl_set_attribute(pygame.GL_DEPTH_SIZE, 24)
            pygame.display.gl_set_attribute(
                pygame.GL_CONTEXT_MAJOR_VERSION, self.config.opengl_major
            )
            pygame.display.gl_set_attribute(
                pygame.GL_CONTEXT_MINOR_VERSION, self.config.opengl_minor
            )

            # Le profil core prépare le moteur à utiliser des shaders modernes.
            if hasattr(pygame, "GL_CONTEXT_PROFILE_MASK"):
                pygame.display.gl_set_attribute(
                    pygame.GL_CONTEXT_PROFILE_MASK,
                    pygame.GL_CONTEXT_PROFILE_CORE,
                )

            flags = pygame.OPENGL | pygame.DOUBLEBUF
            if self.config.resizable:
                flags |= pygame.RESIZABLE

            pygame.display.set_caption(self.config.title)
            try:
                self.screen = pygame.display.set_mode(
                    (self.config.width, self.config.height), flags,
                    vsync=int(self.config.vsync),
                )
            except TypeError:
                # Compatibilité avec les versions de Pygame ne prenant pas vsync en charge.
                self.screen = pygame.display.set_mode(
                    (self.config.width, self.config.height), flags
                )

            self.window_size = self.screen.get_size()
            glViewport(0, 0, max(1, self.window_size[0]), max(1, self.window_size[1]))
            glEnable(GL_DEPTH_TEST)
            glDepthFunc(GL_LESS)
            glClearColor(*self.config.background_color)

            version = glGetString(GL_VERSION)
            renderer = glGetString(GL_RENDERER)
            self.opengl_version = version.decode("utf-8", errors="replace") if version else "Inconnue"
            self.opengl_renderer = renderer.decode("utf-8", errors="replace") if renderer else "Inconnu"

            # Le moteur est marqué prêt avant les hooks initialize des systèmes.
            self.initialized = True
            self.systems.initialize(self)
            LOGGER.info("HORROR ENGINE initialisé.")
            LOGGER.info("OpenGL : %s", self.opengl_version)
            LOGGER.info("Carte graphique : %s", self.opengl_renderer)
        except Exception:
            LOGGER.exception("Impossible d'initialiser HORROR ENGINE.")
            self.shutdown()
            raise

    def handle_event(self, event: pygame.event.Event) -> None:
        """Traite les événements système puis les distribue aux modules."""
        if event.type == pygame.QUIT:
            self.running = False
        elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.running = False
        elif event.type in (pygame.VIDEORESIZE, getattr(pygame, "WINDOWSIZECHANGED", -1)):
            if event.type == pygame.VIDEORESIZE:
                width = getattr(event, "w", self.window_size[0])
                height = getattr(event, "h", self.window_size[1])
            else:
                width, height = self.screen.get_size() if self.screen else self.window_size
            self.window_size = (max(1, int(width)), max(1, int(height)))
            glViewport(0, 0, *self.window_size)

        self.events.emit("input.pygame", event)
        self.systems.dispatch_event(event)

    def update(self, delta_time: float) -> None:
        """Met à jour le temps global puis tous les systèmes moteur."""
        started = time.perf_counter()
        self.delta_time = max(0.0, float(delta_time))
        self.elapsed_time += self.delta_time
        self.events.emit("engine.update", self.delta_time)
        self.systems.update(self.delta_time)
        self.metrics.record("update_ms", (time.perf_counter() - started) * 1000.0)

    def render(self) -> None:
        """Efface les buffers, rend les systèmes puis présente l'image."""
        started = time.perf_counter()
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        self.systems.render()
        pygame.display.flip()
        self.metrics.record("render_ms", (time.perf_counter() - started) * 1000.0)

    def run(self) -> None:
        """Lance la boucle principale jusqu'à la fermeture de la fenêtre."""
        if not self.initialized:
            self.initialize()

        self.running = True
        previous_time = time.perf_counter()
        LOGGER.info("Boucle principale démarrée.")

        try:
            while self.running:
                current_time = time.perf_counter()
                raw_delta = current_time - previous_time
                previous_time = current_time
                self.metrics.record("frame_ms", max(0.0, raw_delta) * 1000.0)

                # Évite les grands sauts de simulation après une pause ou un ralentissement.
                self.delta_time = min(max(raw_delta, 0.0), 0.1)

                for event in pygame.event.get():
                    self.handle_event(event)

                if not self.running:
                    break

                self.update(self.delta_time)
                self.render()
                self.clock.tick(self.config.target_fps)
                self.fps = self.clock.get_fps()
        except KeyboardInterrupt:
            LOGGER.info("Arrêt demandé depuis le clavier.")
        except Exception:
            LOGGER.exception("Erreur pendant la boucle principale.")
            raise
        finally:
            self.shutdown()

    def shutdown(self) -> None:
        """Arrête les systèmes puis libère proprement les ressources Pygame."""
        self.running = False
        self.systems.shutdown()
        self.events.clear()
        if pygame.get_init():
            pygame.quit()
        self.screen = None
        self.initialized = False
        LOGGER.info("HORROR ENGINE arrêté.")


def configure_logging() -> None:
    """Configure des journaux lisibles dans le terminal."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%H:%M:%S",
        handlers=[logging.StreamHandler(sys.stdout)],
    )
