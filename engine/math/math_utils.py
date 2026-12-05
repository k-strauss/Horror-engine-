"""Fonctions mathématiques communes au moteur."""
import math

EPSILON = 1e-8

def clamp(value: float, minimum: float, maximum: float) -> float:
    if minimum > maximum: raise ValueError("minimum doit être inférieur ou égal à maximum.")
    return max(minimum, min(maximum, value))

def lerp(start: float, end: float, amount: float) -> float:
    return start + (end - start) * amount

def inverse_lerp(start: float, end: float, value: float) -> float:
    if math.isclose(start, end, abs_tol=EPSILON): return 0.0
    return (value - start) / (end - start)

def radians(degrees: float) -> float:
    return math.radians(degrees)

def degrees(radians_value: float) -> float:
    return math.degrees(radians_value)

def nearly_equal(a: float, b: float, tolerance: float = 1e-6) -> bool:
    return abs(a - b) <= tolerance
