"""Quaternions pour rotations 3D sans blocage de cardan."""
from __future__ import annotations
from dataclasses import dataclass
import math
from .vector3 import Vector3

@dataclass(frozen=True, slots=True)
class Quaternion:
    x: float = 0.0
    y: float = 0.0
    z: float = 0.0
    w: float = 1.0

    def __mul__(self, other: Quaternion) -> Quaternion:
        return Quaternion(
            self.w*other.x + self.x*other.w + self.y*other.z - self.z*other.y,
            self.w*other.y - self.x*other.z + self.y*other.w + self.z*other.x,
            self.w*other.z + self.x*other.y - self.y*other.x + self.z*other.w,
            self.w*other.w - self.x*other.x - self.y*other.y - self.z*other.z,
        )
    def length(self) -> float:
        return math.sqrt(self.x*self.x+self.y*self.y+self.z*self.z+self.w*self.w)
    def normalized(self) -> Quaternion:
        length = self.length()
        if length <= 1e-12: return Quaternion()
        return Quaternion(self.x/length,self.y/length,self.z/length,self.w/length)
    def conjugate(self) -> Quaternion:
        return Quaternion(-self.x,-self.y,-self.z,self.w)
    def inverse(self) -> Quaternion:
        norm = self.length() ** 2
        if norm <= 1e-12: raise ZeroDivisionError("Quaternion nul non inversible.")
        c = self.conjugate()
        return Quaternion(c.x/norm,c.y/norm,c.z/norm,c.w/norm)
    def rotate_vector(self, vector: Vector3) -> Vector3:
        q = self.normalized()
        p = Quaternion(vector.x,vector.y,vector.z,0.0)
        result = q * p * q.conjugate()
        return Vector3(result.x,result.y,result.z)
    @classmethod
    def from_axis_angle(cls, axis: Vector3, angle_radians: float) -> Quaternion:
        direction = axis.normalized()
        if direction.length() <= 1e-12: raise ValueError("L'axe de rotation ne peut pas être nul.")
        half = angle_radians * 0.5
        s = math.sin(half)
        return cls(direction.x*s,direction.y*s,direction.z*s,math.cos(half)).normalized()
    @classmethod
    def from_euler(cls, euler: Vector3) -> Quaternion:
        cx,sx=math.cos(euler.x/2),math.sin(euler.x/2)
        cy,sy=math.cos(euler.y/2),math.sin(euler.y/2)
        cz,sz=math.cos(euler.z/2),math.sin(euler.z/2)
        return cls(sx*cy*cz-cx*sy*sz,cx*sy*cz+sx*cy*sz,cx*cy*sz-sx*sy*cz,cx*cy*cz+sx*sy*sz).normalized()
