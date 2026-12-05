"""Transformation locale d'un objet 3D."""
from __future__ import annotations
from dataclasses import dataclass, field
import math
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

    @classmethod
    def from_matrix(cls, matrix: Matrix4) -> "Transform":
        """Décompose une matrice TRS sans cisaillement en position/rotation/échelle."""
        rows=matrix.rows
        if any(abs(rows[3][i] - expected) > 1e-6 for i,expected in enumerate((0.,0.,0.,1.))):
            raise ValueError("La matrice ne représente pas une transformation affine.")
        columns=[Vector3(rows[0][i],rows[1][i],rows[2][i]) for i in range(3)]
        sx,sy,sz=(column.length() for column in columns)
        if min(sx,sy,sz) <= 1e-12:
            raise ValueError("Impossible de décomposer une échelle nulle.")
        if columns[0].dot(columns[1].cross(columns[2])) < 0:
            sx=-sx
        r00,r10,r20=rows[0][0]/sx,rows[1][0]/sx,rows[2][0]/sx
        r01,r11,r21=rows[0][1]/sy,rows[1][1]/sy,rows[2][1]/sy
        r02,r12,r22=rows[0][2]/sz,rows[1][2]/sz,rows[2][2]/sz
        axes=((r00,r10,r20),(r01,r11,r21),(r02,r12,r22))
        for i in range(3):
            for j in range(i+1,3):
                if abs(sum(axes[i][k]*axes[j][k] for k in range(3))) > 1e-5:
                    raise ValueError("La matrice contient un cisaillement non représentable en TRS.")
        trace=r00+r11+r22
        if trace>0:
            s=math.sqrt(trace+1.0)*2
            q=Quaternion((r21-r12)/s,(r02-r20)/s,(r10-r01)/s,0.25*s)
        elif r00>r11 and r00>r22:
            s=math.sqrt(1+r00-r11-r22)*2
            q=Quaternion(0.25*s,(r01+r10)/s,(r02+r20)/s,(r21-r12)/s)
        elif r11>r22:
            s=math.sqrt(1+r11-r00-r22)*2
            q=Quaternion((r01+r10)/s,0.25*s,(r12+r21)/s,(r02-r20)/s)
        else:
            s=math.sqrt(1+r22-r00-r11)*2
            q=Quaternion((r02+r20)/s,(r12+r21)/s,0.25*s,(r10-r01)/s)
        return cls(Vector3(rows[0][3],rows[1][3],rows[2][3]),q.normalized(),Vector3(sx,sy,sz))
