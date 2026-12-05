"""Transformation locale d'un objet 3D."""
from __future__ import annotations
from dataclasses import dataclass, field
from .matrix4 import Matrix4
from .quaternion import Quaternion
from .vector3 import Vector3

@dataclass(slots=True)
class Transform:
    position: Vector3 = field(default_factory=Vector3)
    rotation: Quaternion = field(default_factory=Quaternion)
    scale: Vector3 = field(default_factory=lambda: Vector3(1.0,1.0,1.0))

    def matrix(self) -> Matrix4:
        q=self.rotation.normalized()
        x,y,z,w=q.x,q.y,q.z,q.w
        rotation=Matrix4((
            (1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w),0.),
            (2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w),0.),
            (2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y),0.),
            (0.,0.,0.,1.),
        ))
        return Matrix4.translation(self.position) @ rotation @ Matrix4.scale(self.scale)

    def transform_point(self, point: Vector3) -> Vector3:
        return self.matrix().transform_point(point)
