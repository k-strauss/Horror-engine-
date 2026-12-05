"""Tests de non-régression de la bibliothèque mathématique 3D."""
import math
import unittest
from engine.math import Matrix4, Quaternion, Transform, Vector2, Vector3, Vector4, clamp, lerp

class VectorTests(unittest.TestCase):
    def test_vector2_arithmetic_and_normalization(self):
        v=Vector2(3,4)
        self.assertEqual((v+Vector2(1,2)).to_tuple(),(4,6))
        self.assertAlmostEqual(v.normalized().length(),1)
        self.assertEqual(Vector2().normalized(),Vector2())
    def test_vector3_dot_cross_and_distance(self):
        x,y=Vector3.RIGHT,Vector3.UP
        self.assertEqual(x.dot(y),0)
        self.assertEqual(x.cross(y),Vector3(0,0,1))
        self.assertAlmostEqual(x.distance_to(y),math.sqrt(2))
    def test_zero_division_is_rejected(self):
        with self.assertRaises(ZeroDivisionError): Vector3(1,2,3)/0

class MatrixTests(unittest.TestCase):
    def test_identity_translation_and_scale(self):
        identity=Matrix4.identity()
        self.assertEqual(identity.transform_point(Vector3(2,3,4)),Vector3(2,3,4))
        translated=Matrix4.translation(Vector3(5,0,-2))
        self.assertEqual(translated.transform_point(Vector3(1,2,3)),Vector3(6,2,1))
        self.assertEqual(Matrix4.scale(Vector3(2,3,4)).transform_point(Vector3(1,1,1)),Vector3(2,3,4))
    def test_matrix_inverse(self):
        m=Matrix4.translation(Vector3(4,-2,7)) @ Matrix4.scale(Vector3(2,3,4))
        result=m @ m.inverse()
        for r in range(4):
            for c in range(4): self.assertAlmostEqual(result.rows[r][c],1.0 if r==c else 0.0)
    def test_singular_matrix_rejected(self):
        with self.assertRaises(ValueError): Matrix4.scale(Vector3(1,0,1)).inverse()
    def test_projection_validation_and_layout(self):
        p=Matrix4.perspective(math.radians(60),16/9,0.1,100)
        self.assertEqual(len(p.to_opengl()),16)
        with self.assertRaises(ValueError): Matrix4.perspective(1,0,0.1,100)
    def test_look_at_places_eye_at_origin(self):
        view=Matrix4.look_at(Vector3(0,0,5),Vector3(0,0,0),Vector3.UP)
        self.assertTrue(view.transform_point(Vector3(0,0,5)).almost_equal(Vector3.ZERO))

class RotationAndTransformTests(unittest.TestCase):
    def test_quaternion_rotates_vector(self):
        q=Quaternion.from_axis_angle(Vector3.UP,math.pi/2)
        rotated=q.rotate_vector(Vector3(0,0,-1))
        self.assertTrue(rotated.almost_equal(Vector3(-1,0,0)))
    def test_quaternion_rejects_zero_axis(self):
        with self.assertRaises(ValueError): Quaternion.from_axis_angle(Vector3.ZERO,1)
    def test_transform_composes_position_rotation_scale(self):
        t=Transform(position=Vector3(10,0,0),scale=Vector3(2,2,2))
        self.assertEqual(t.transform_point(Vector3(1,0,0)),Vector3(12,0,0))
    def test_scalar_helpers(self):
        self.assertEqual(clamp(5,0,3),3)
        self.assertEqual(lerp(0,10,0.5),5)

if __name__=="__main__": unittest.main()
