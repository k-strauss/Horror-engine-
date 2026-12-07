"""Composants audio attachables aux objets d'une scène."""
from __future__ import annotations

import math
from uuid import UUID
from pathlib import Path

from .component import Component


class AudioSourceComponent(Component):
    """Source sonore 2D/3D, attachée à la position monde d'un GameObject."""

    BUSES = ("SFX", "AMBIANCE")

    def __init__(
        self,
        sound_path: str = "",
        volume: float = 1.0,
        loop: bool = False,
        spatial: bool = True,
        min_distance: float = 1.0,
        max_distance: float = 20.0,
        bus: str = "SFX",
        echo_amount: float = 0.0,
        echo_delay_ms: int = 180,
        sound_guid: str | None = None,
    ) -> None:
        super().__init__()
        self.sound_path = self._path(sound_path)
        if sound_guid is not None:
            if not isinstance(sound_guid, str):
                raise ValueError("Le GUID audio doit être une chaîne UUID ou None.")
            try:
                sound_guid = str(UUID(sound_guid))
            except (ValueError, AttributeError) as error:
                raise ValueError("Le GUID audio doit être un UUID valide.") from error
        self.sound_guid = sound_guid
        self.volume = self._bounded(volume, 0.0, 1.0, "volume")
        if not isinstance(loop, bool) or not isinstance(spatial, bool):
            raise ValueError("loop et spatial doivent être booléens.")
        self.loop = loop
        self.spatial = spatial
        self.min_distance = self._bounded(min_distance, 0.1, 10000.0, "distance minimale")
        self.max_distance = self._bounded(max_distance, 0.1, 10000.0, "distance maximale")
        if self.max_distance <= self.min_distance:
            raise ValueError("La distance maximale doit dépasser la distance minimale.")
        if not isinstance(bus, str) or bus not in self.BUSES:
            raise ValueError(f"Bus audio inconnu : {bus!r}.")
        self.bus = bus
        self.echo_amount = self._bounded(echo_amount, 0.0, 0.8, "quantité d'écho")
        if not isinstance(echo_delay_ms, int) or isinstance(echo_delay_ms, bool) or not 40 <= echo_delay_ms <= 1000:
            raise ValueError("Le délai d'écho doit être un entier entre 40 et 1000 ms.")
        self.echo_delay_ms = echo_delay_ms

    @staticmethod
    def _bounded(value: float, minimum: float, maximum: float, label: str) -> float:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(f"{label} doit être numérique.")
        result = float(value)
        if not math.isfinite(result) or not minimum <= result <= maximum:
            raise ValueError(f"{label} doit être compris entre {minimum} et {maximum}.")
        return result

    @staticmethod
    def _path(value: str) -> str:
        if not isinstance(value, str):
            raise ValueError("Le chemin audio doit être une chaîne.")
        clean = value.strip()
        if len(clean) > 1024 or "\x00" in clean:
            raise ValueError("Le chemin audio est invalide ou trop long.")
        return clean

    def set_distances(self, minimum: float, maximum: float) -> None:
        low = self._bounded(minimum, 0.1, 10000.0, "distance minimale")
        high = self._bounded(maximum, 0.1, 10000.0, "distance maximale")
        if high <= low:
            raise ValueError("La distance maximale doit dépasser la distance minimale.")
        self.min_distance, self.max_distance = low, high
