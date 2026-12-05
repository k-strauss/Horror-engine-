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


LOGGER = logging.getLogger("horror_engine")


class Engine:
    """Gère Pygame, le contexte OpenGL, les événements et le temps moteur."""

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

    def initialize(self) -> None:
        """Initialise SDL/Pygame puis crée un contexte OpenGL 3.3."""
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
                    (self.config.width, self.config.height), flags, vsync=int(self.config.vsync)
                )
            except TypeError:
                # Compatibilité avec les versions de Pygame ne prenant pas vsync en charge.
                self.screen = pygame.display.set_mode(
                    (self.config.width, self.config.height), flags
                )

            self.window_size = self.screen.get_size()
            glViewport(0, 0, *self.window_size)
            glEnable(GL_DEPTH_TEST)
            glDepthFunc(GL_LESS)
            glClearColor(*self.config.background_color)

            version = glGetString(GL_VERSION)
            renderer = glGetString(GL_RENDERER)
            self.opengl_version = version.decode("utf-8", errors="replace") if version else "Inconnue"
            self.opengl_renderer = renderer.decode("utf-8", errors="replace") if renderer else "Inconnu"

            self.initialized = True
            LOGGER.info("HORROR ENGINE initialisé.")
            LOGGER.info("OpenGL : %s", self.opengl_version)
            LOGGER.info("Carte graphique : %s", self.opengl_renderer)
        except Exception:
            LOGGER.exception("Impossible d'initialiser HORROR ENGINE.")
            self.shutdown()
            raise

    def handle_event(self, event: pygame.event.Event) -> None:
        """Traite les événements système de base."""
        if event.type == pygame.QUIT:
            self.running = False
        elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.running = False
        elif event.type in (pygame.VIDEORESIZE, getattr(pygame, "WINDOWSIZECHANGED", -1)):
            if self.screen is not None:
                self.window_size = self.screen.get_size()
                glViewport(0, 0, *self.window_size)

    def update(self, delta_time: float) -> None:
        """Mettra à jour les scènes et systèmes dans les prochaines étapes."""
        # Le temps écoulé est conservé ici pour les futurs systèmes du moteur.
        self.elapsed_time += delta_time

    def render(self) -> None:
        """Efface l'image et le tampon de profondeur avant le rendu de la scène."""
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        pygame.display.flip()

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

                # Évite les grands sauts de simulation après une pause ou un ralentissement.
                self.delta_time = min(raw_delta, 0.1)
                self.fps = self.clock.get_fps()

                for event in pygame.event.get():
                    self.handle_event(event)

                if not self.running:
                    break

                self.update(self.delta_time)
                self.render()
                self.clock.tick(self.config.target_fps)
        except KeyboardInterrupt:
            LOGGER.info("Arrêt demandé depuis le clavier.")
        except Exception:
            LOGGER.exception("Erreur pendant la boucle principale.")
            raise
        finally:
            self.shutdown()

    def shutdown(self) -> None:
        """Libère proprement les ressources Pygame."""
        self.running = False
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
