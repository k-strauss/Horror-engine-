"""Configuration centralisée du noyau HORROR ENGINE."""

from dataclasses import dataclass


@dataclass(slots=True)
class EngineConfig:
    """Paramètres de démarrage de la fenêtre et de la boucle moteur."""

    title: str = "HORROR ENGINE — Éditeur 3D"
    width: int = 1280
    height: int = 720
    min_width: int = 800
    min_height: int = 500
    target_fps: int = 144
    background_color: tuple[float, float, float, float] = (0.025, 0.028, 0.035, 1.0)
    resizable: bool = True
    vsync: bool = True
    opengl_major: int = 3
    opengl_minor: int = 3

    def validate(self) -> None:
        """Vérifie les paramètres avant de créer le contexte graphique."""
        if self.width < self.min_width or self.height < self.min_height:
            raise ValueError("La résolution initiale est inférieure à la taille minimale.")
        if self.min_width <= 0 or self.min_height <= 0:
            raise ValueError("Les dimensions minimales doivent être positives.")
        if self.target_fps <= 0:
            raise ValueError("target_fps doit être supérieur à zéro.")
        if len(self.background_color) != 4:
            raise ValueError("background_color doit contenir quatre composantes RGBA.")
        if not all(0.0 <= value <= 1.0 for value in self.background_color):
            raise ValueError("Les composantes RGBA doivent être comprises entre 0 et 1.")
