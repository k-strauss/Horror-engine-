"""Vecteur 3D et opérations spatiales."""
from __future__ import annotations
from dataclasses import dataclass
import math

@dataclass(frozen=True, slots=True)
class Vector3:
    x: float = 0.0
    y: float = 0.0
    z: float = 0.0

    def __add__(self, other: Vector3) -> Vector3:
        return Vector3(self.x + other.x, self.y + other.y, self.z + other.z)
    def __sub__(self, other: Vector3) -> Vector3:
        return Vector3(self.x - other.x, self.y - other.y, self.z - other.z)
    def __neg__(self) -> Vector3:
        return Vector3(-self.x, -self.y, -self.z)
    def __mul__(self, scalar: float) -> Vector3:
        return Vector3(self.x * scalar, self.y * scalar, self.z * scalar)
    def __rmul__(self, scalar: float) -> Vector3:
        return self * scalar
    def __truediv__(self, scalar: float) -> Vector3:
        if abs(scalar) <= 1e-12: raise ZeroDivisionError("Division d'un Vector3 par zéro.")
        return Vector3(self.x / scalar, self.y / scalar, self.z / scalar)
    def dot(self, other: Vector3) -> float:
        return self.x * other.x + self.y * other.y + self.z * other.z
    def cross(self, other: Vector3) -> Vector3:
        return Vector3(self.y*other.z-self.z*other.y, self.z*other.x-self.x*other.z, self.x*other.y-self.y*other.x)
    def length_squared(self) -> float:
        return self.dot(self)
    def length(self) -> float:
        return math.sqrt(self.length_squared())
    def normalized(self) -> Vector3:
        length = self.length()
        return self / length if length > 1e-12 else Vector3()
    def distance_to(self, other: Vector3) -> float:
        return (self - other).length()
    def lerp(self, other: Vector3, amount: float) -> Vector3:
        return self + (other - self) * amount
    def almost_equal(self, other: Vector3, tolerance: float = 1e-6) -> bool:
        return self.distance_to(other) <= tolerance
    def to_tuple(self) -> tuple[float, float, float]:
        return (self.x, self.y, self.z)

Vector3.ZERO = Vector3()
Vector3.ONE = Vector3(1.0, 1.0, 1.0)
Vector3.RIGHT = Vector3(1.0, 0.0, 0.0)
Vector3.UP = Vector3(0.0, 1.0, 0.0)
Vector3.FORWARD = Vector3(0.0, 0.0, -1.0)
