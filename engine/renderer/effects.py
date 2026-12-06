"""Simulation légère et déterministe de particules d'ambiance pour le viewport."""
from __future__ import annotations

from dataclasses import dataclass
import math
import random


@dataclass(slots=True)
class Particle:
    """Particule ambiante exprimée en coordonnées monde."""

    position: tuple[float, float, float]
    velocity: tuple[float, float, float]
    color: tuple[float, float, float]
    size: float
    alpha: float
    age: float
    lifetime: float


class ParticleSystem:
    """Génère poussière, fumée ou braises autour de la caméra."""

    STYLES = ("Poussière", "Fumée", "Braises")

    def __init__(self, count: int = 100, seed: int = 17, style: str = "Poussière") -> None:
        if isinstance(count, bool) or not isinstance(count, int) or not 0 <= count <= 1000:
            raise ValueError("Le nombre de particules doit être un entier entre 0 et 1000.")
        if style not in self.STYLES:
            raise ValueError(f"Style de particules inconnu : {style}")
        self.count = count
        self.style = style
        self._random = random.Random(seed)
        self._camera_position = (0.0, 0.0, 0.0)
        self.particles = [self._spawn() for _ in range(count)]

    def set_style(self, style: str) -> None:
        if style not in self.STYLES:
            raise ValueError(f"Style de particules inconnu : {style}")
        if style == self.style:
            return
        self.style = style
        self.particles = [self._spawn() for _ in range(self.count)]

    def set_count(self, count: int) -> None:
        if isinstance(count, bool) or not isinstance(count, int) or not 0 <= count <= 1000:
            raise ValueError("Le nombre de particules doit être un entier entre 0 et 1000.")
        while len(self.particles) < count:
            self.particles.append(self._spawn())
        if len(self.particles) > count:
            del self.particles[count:]
        self.count = count

    def _spawn(self) -> Particle:
        rng = self._random
        x = self._camera_position[0] + rng.uniform(-9.0, 9.0)
        y = self._camera_position[1] + rng.uniform(-4.5, 4.5)
        z = self._camera_position[2] + rng.uniform(-9.0, 9.0)
        if self.style == "Fumée":
            velocity = (rng.uniform(-0.12, 0.12), rng.uniform(0.18, 0.55), rng.uniform(-0.12, 0.12))
            color, size, lifetime = (0.48, 0.52, 0.58), rng.uniform(5.0, 11.0), rng.uniform(5.0, 10.0)
        elif self.style == "Braises":
            velocity = (rng.uniform(-0.18, 0.18), rng.uniform(0.25, 0.8), rng.uniform(-0.18, 0.18))
            color, size, lifetime = (1.0, rng.uniform(0.22, 0.48), 0.06), rng.uniform(2.0, 4.5), rng.uniform(1.5, 4.0)
        else:
            velocity = (rng.uniform(-0.16, 0.16), rng.uniform(-0.08, 0.12), rng.uniform(-0.16, 0.16))
            color, size, lifetime = (0.72, 0.78, 0.82), rng.uniform(1.2, 2.8), rng.uniform(4.0, 9.0)
        return Particle((x, y, z), velocity, color, size, rng.uniform(0.25, 0.75), 0.0, lifetime)

    def update(self, delta_time: float, camera_position) -> None:
        dt = float(delta_time)
        if not math.isfinite(dt) or dt < 0.0:
            raise ValueError("Le delta_time doit être fini et positif ou nul.")
        if len(camera_position) != 3:
            raise ValueError("La position caméra doit contenir trois coordonnées.")
        camera = tuple(float(value) for value in camera_position)
        if not all(math.isfinite(value) for value in camera):
            raise ValueError("La position caméra doit être finie.")
        shift = tuple(camera[i] - self._camera_position[i] for i in range(3))
        self._camera_position = camera
        step = min(dt, 0.1)
        for index, particle in enumerate(self.particles):
            if particle.age + step >= particle.lifetime:
                self.particles[index] = self._spawn()
                continue
            particle.position = tuple(
                particle.position[axis] + shift[axis] + particle.velocity[axis] * step
                for axis in range(3)
            )
            particle.age += step
            fade_in = min(1.0, particle.age / 0.6)
            fade_out = min(1.0, (particle.lifetime - particle.age) / 1.0)
            particle.alpha = max(0.0, min(1.0, fade_in, fade_out)) * 0.62

    def vertex_data(self) -> tuple[float, ...]:
        """Retourne les attributs position(3), taille(1), couleur(3), alpha(1)."""
        values: list[float] = []
        for particle in self.particles:
            values.extend(particle.position)
            values.append(particle.size)
            values.extend(particle.color)
            values.append(particle.alpha)
        return tuple(values)
