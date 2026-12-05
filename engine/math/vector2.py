"""Vecteur mathématique 2D pour HORROR ENGINE."""
from __future__ import annotations
from dataclasses import dataclass
import math

@dataclass(frozen=True, slots=True)
class Vector2:
    x: float = 0.0
    y: float = 0.0

    def __add__(self, other: Vector2) -> Vector2:
        return Vector2(self.x + other.x, self.y + other.y)
    def __sub__(self, other: Vector2) -> Vector2:
        return Vector2(self.x - other.x, self.y - other.y)
    def __mul__(self, scalar: float) -> Vector2:
        return Vector2(self.x * scalar, self.y * scalar)
    def __rmul__(self, scalar: float) -> Vector2:
        return self * scalar
    def __truediv__(self, scalar: float) -> Vector2:
        if abs(scalar) <= 1e-12: raise ZeroDivisionError("Division d'un Vector2 par zéro.")
        return Vector2(self.x / scalar, self.y / scalar)
    def dot(self, other: Vector2) -> float:
        return self.x * other.x + self.y * other.y
    def length_squared(self) -> float:
        return self.dot(self)
    def length(self) -> float:
        return math.sqrt(self.length_squared())
    def normalized(self) -> Vector2:
        length = self.length()
        return self / length if length > 1e-12 else Vector2()
    def distance_to(self, other: Vector2) -> float:
        return (self - other).length()
    def to_tuple(self) -> tuple[float, float]:
        return (self.x, self.y)
