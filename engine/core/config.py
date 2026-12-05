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
        """Vérifie tous les paramètres avant de créer le contexte graphique."""
        if not isinstance(self.title, str) or not self.title.strip():
            raise ValueError("Le titre de la fenêtre ne peut pas être vide.")
        dimensions = (self.width, self.height, self.min_width, self.min_height)
        if any(not isinstance(value, int) or isinstance(value, bool) for value in dimensions):
            raise ValueError("Les dimensions de fenêtre doivent être des entiers.")
        if self.min_width <= 0 or self.min_height <= 0:
            raise ValueError("Les dimensions minimales doivent être positives.")
        if self.width < self.min_width or self.height < self.min_height:
            raise ValueError("La résolution initiale est inférieure à la taille minimale.")
        if not isinstance(self.target_fps, int) or isinstance(self.target_fps, bool) or self.target_fps <= 0:
            raise ValueError("target_fps doit être un entier supérieur à zéro.")
        if (
            not isinstance(self.opengl_major, int) or isinstance(self.opengl_major, bool)
            or not isinstance(self.opengl_minor, int) or isinstance(self.opengl_minor, bool)
            or self.opengl_major < 3 or not 0 <= self.opengl_minor <= 9
        ):
            raise ValueError("La version OpenGL demandée est invalide (3.0 minimum).")
        if not isinstance(self.background_color, (tuple, list)) or len(self.background_color) != 4:
            raise ValueError("background_color doit contenir quatre composantes RGBA.")
        if not all(
            isinstance(value, (int, float)) and not isinstance(value, bool)
            and 0.0 <= value <= 1.0
            for value in self.background_color
        ):
            raise ValueError("Les composantes RGBA doivent être des nombres compris entre 0 et 1.")
