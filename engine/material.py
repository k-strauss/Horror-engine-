"""Matériau de surface PBR simplifié pour HORROR ENGINE."""
from __future__ import annotations

from dataclasses import dataclass
import math
from uuid import UUID


@dataclass(slots=True)
class Material:
    """Paramètres de surface physiques ; texture optionnelle en chemin local."""

    base_color: tuple[float, float, float] = (0.72, 0.76, 0.82)
    metallic: float = 0.0
    roughness: float = 0.72
    emissive: tuple[float, float, float] = (0.0, 0.0, 0.0)
    texture_path: str | None = None
    uv_tiling: tuple[float, float] = (1.0, 1.0)
    texture_guid: str | None = None

    def __post_init__(self) -> None:
        self.base_color = self._color(self.base_color, "couleur de base")
        self.emissive = self._color(self.emissive, "émission", maximum=100.0)
        self.metallic = self._factor(self.metallic, "métallique", 0.0, 1.0)
        self.roughness = self._factor(self.roughness, "rugosité", 0.04, 1.0)
        if self.texture_guid is not None:
            if not isinstance(self.texture_guid, str):
                raise ValueError("Le GUID de texture doit être une chaîne UUID ou None.")
            try:
                self.texture_guid = str(UUID(self.texture_guid))
            except (ValueError, AttributeError) as error:
                raise ValueError("Le GUID de texture doit être un UUID valide.") from error
        if self.texture_path is not None:
            if not isinstance(self.texture_path, str) or not self.texture_path.strip():
                raise ValueError("Le chemin de texture doit être une chaîne non vide ou None.")
            self.texture_path = self.texture_path.strip()
            if len(self.texture_path) > 1024:
                raise ValueError("Le chemin de texture est trop long.")
        if not isinstance(self.uv_tiling, (tuple, list)) or len(self.uv_tiling) != 2:
            raise ValueError("Le tiling UV doit contenir deux nombres.")
        self.uv_tiling = tuple(self._factor(v, "tiling UV", 0.001, 1000.0) for v in self.uv_tiling)

    @staticmethod
    def _factor(value: float, label: str, minimum: float, maximum: float) -> float:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(f"{label} doit être numérique.")
        result = float(value)
        if not math.isfinite(result) or not minimum <= result <= maximum:
            raise ValueError(f"{label} doit être compris entre {minimum} et {maximum}.")
        return result

    @classmethod
    def _color(cls, values, label: str, maximum: float = 1.0) -> tuple[float, float, float]:
        if not isinstance(values, (tuple, list)) or len(values) != 3:
            raise ValueError(f"{label} doit contenir trois composantes RGB.")
        return tuple(cls._factor(value, label, 0.0, maximum) for value in values)
