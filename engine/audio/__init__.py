"""Systèmes et utilitaires audio de HORROR ENGINE."""
from .dsp import apply_echo_pcm16
from .system import AudioSystem

__all__ = ["AudioSystem", "apply_echo_pcm16"]
