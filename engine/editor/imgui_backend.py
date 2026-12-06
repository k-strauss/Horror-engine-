"""Backend Dear ImGui/Pygame compatible avec un contexte OpenGL 3.3 core profile.

Le PygameRenderer fourni par pyimgui hérite du pipeline fixe (GL_ALPHA,
glBegin...), refusé par les contextes core profile créés par le moteur.
"""

from __future__ import annotations

from imgui.integrations.opengl import ProgrammablePipelineRenderer
from imgui.integrations.pygame import PygameRenderer


class CoreProfilePygameRenderer(ProgrammablePipelineRenderer):
    """Gestion des entrées Pygame de pyimgui avec le rendu par shaders."""

    _custom_key = PygameRenderer._custom_key
    _map_keys = PygameRenderer._map_keys
    process_event = PygameRenderer.process_event
    process_inputs = PygameRenderer.process_inputs

    def __init__(self) -> None:
        super().__init__()
        self._gui_time = None
        self.custom_key_map = {}
        self._map_keys()
