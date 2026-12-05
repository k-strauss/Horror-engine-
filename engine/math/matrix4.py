"""Matrice 4x4 : stockage ligne par ligne, vecteurs colonnes."""
from __future__ import annotations
from dataclasses import dataclass
import math
from .vector3 import Vector3
from .vector4 import Vector4

@dataclass(frozen=True, slots=True)
class Matrix4:
    rows: tuple[tuple[float,float,float,float], ...]
    def __post_init__(self):
        if len(self.rows)!=4 or any(len(row)!=4 for row in self.rows):
            raise ValueError("Une Matrix4 doit contenir exactement 4 lignes de 4 valeurs.")
    @classmethod
    def identity(cls):
        return cls(((1.,0.,0.,0.),(0.,1.,0.,0.),(0.,0.,1.,0.),(0.,0.,0.,1.)))
    @classmethod
    def translation(cls, v: Vector3):
        return cls(((1.,0.,0.,v.x),(0.,1.,0.,v.y),(0.,0.,1.,v.z),(0.,0.,0.,1.)))
    @classmethod
    def scale(cls, v: Vector3):
        return cls(((v.x,0.,0.,0.),(0.,v.y,0.,0.),(0.,0.,v.z,0.),(0.,0.,0.,1.)))
    @classmethod
    def rotation_x(cls,a:float):
        c,s=math.cos(a),math.sin(a)
        return cls(((1.,0.,0.,0.),(0.,c,-s,0.),(0.,s,c,0.),(0.,0.,0.,1.)))
    @classmethod
    def rotation_y(cls,a:float):
        c,s=math.cos(a),math.sin(a)
        return cls(((c,0.,s,0.),(0.,1.,0.,0.),(-s,0.,c,0.),(0.,0.,0.,1.)))
    @classmethod
    def rotation_z(cls,a:float):
        c,s=math.cos(a),math.sin(a)
        return cls(((c,-s,0.,0.),(s,c,0.,0.),(0.,0.,1.,0.),(0.,0.,0.,1.)))
    @classmethod
    def perspective(cls,fov_y_radians:float,aspect:float,near:float,far:float):
        if not 0.0 < fov_y_radians < math.pi: raise ValueError("Le champ de vision doit être entre 0 et pi.")
        if aspect<=0 or near<=0 or far<=near: raise ValueError("Paramètres de perspective invalides.")
        f=1.0/math.tan(fov_y_radians/2.0)
        return cls(((f/aspect,0.,0.,0.),(0.,f,0.,0.),(0.,0.,(far+near)/(near-far),(2*far*near)/(near-far)),(0.,0.,-1.,0.)))
    @classmethod
    def orthographic(cls,left:float,right:float,bottom:float,top:float,near:float,far:float):
        if right==left or top==bottom or far==near: raise ValueError("Volume orthographique invalide.")
        return cls(((2/(right-left),0.,0.,-(right+left)/(right-left)),(0.,2/(top-bottom),0.,-(top+bottom)/(top-bottom)),(0.,0.,-2/(far-near),-(far+near)/(far-near)),(0.,0.,0.,1.)))
    @classmethod
    def look_at(cls,eye:Vector3,target:Vector3,up:Vector3):
        forward=(target-eye).normalized()
        if forward.length()<=1e-12: raise ValueError("La caméra et la cible ne peuvent pas être confondues.")
        side=forward.cross(up).normalized()
        if side.length()<=1e-12: raise ValueError("Le vecteur up ne peut pas être parallèle à la direction de vue.")
        true_up=side.cross(forward)
        return cls(((side.x,side.y,side.z,-side.dot(eye)),(true_up.x,true_up.y,true_up.z,-true_up.dot(eye)),(-forward.x,-forward.y,-forward.z,forward.dot(eye)),(0.,0.,0.,1.)))
    def __matmul__(self, other: Matrix4):
        return Matrix4(tuple(tuple(sum(self.rows[r][k]*other.rows[k][c] for k in range(4)) for c in range(4)) for r in range(4)))
    def transform_vector4(self,v:Vector4):
        a=v.to_tuple()
        out=[sum(self.rows[r][c]*a[c] for c in range(4)) for r in range(4)]
        return Vector4(*out)
    def transform_point(self,v:Vector3):
        out=self.transform_vector4(Vector4(v.x,v.y,v.z,1.))
        if abs(out.w)>1e-12 and abs(out.w-1.)>1e-12:
            return Vector3(out.x/out.w,out.y/out.w,out.z/out.w)
        return Vector3(out.x,out.y,out.z)
    def transform_direction(self,v:Vector3):
        out=self.transform_vector4(Vector4(v.x,v.y,v.z,0.))
        return Vector3(out.x,out.y,out.z)
    def transpose(self):
        return Matrix4(tuple(tuple(self.rows[c][r] for c in range(4)) for r in range(4)))
    def inverse(self):
        # Élimination de Gauss-Jordan avec pivot partiel.
        a=[list(self.rows[r])+[1. if r==c else 0. for c in range(4)] for r in range(4)]
        for col in range(4):
            pivot=max(range(col,4),key=lambda r:abs(a[r][col]))
            if abs(a[pivot][col])<=1e-12: raise ValueError("Matrice singulière : inverse impossible.")
            a[col],a[pivot]=a[pivot],a[col]
            divisor=a[col][col]
            a[col]=[v/divisor for v in a[col]]
            for row in range(4):
                if row==col: continue
                factor=a[row][col]
                a[row]=[a[row][i]-factor*a[col][i] for i in range(8)]
        return Matrix4(tuple(tuple(a[r][c+4] for c in range(4)) for r in range(4)))
    def to_opengl(self):
        """Retourne 16 flottants column-major pour glUniformMatrix4fv."""
        return tuple(self.rows[r][c] for c in range(4) for r in range(4))
