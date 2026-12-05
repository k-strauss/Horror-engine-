"""Tests des maillages, primitives et composants de géométrie."""

import math
import unittest

from engine.geometry import (
    MeshComponent,
    MeshData,
    create_cube,
    create_cylinder,
    create_plane,
    create_uv_sphere,
)
from engine.math import Vector3
from engine.scene import GameObject


class MeshDataTests(unittest.TestCase):
    def test_rejects_empty_or_incomplete_mesh(self):
        with self.assertRaises(ValueError):
            MeshData((), ())
        with self.assertRaises(ValueError):
            MeshData((Vector3.ZERO,), (0, 0))

    def test_rejects_invalid_indices_and_attribute_counts(self):
        positions = (Vector3.ZERO, Vector3.RIGHT, Vector3.UP)
        with self.assertRaises(ValueError):
            MeshData(positions, (0, 1, 3))
        with self.assertRaises(ValueError):
            MeshData(positions, (0, 1, 2), normals=(Vector3.UP,))

    def test_rejects_zero_normal_and_non_finite_data(self):
        positions = (Vector3.ZERO, Vector3.RIGHT, Vector3.UP)
        with self.assertRaises(ValueError):
            MeshData(positions, (0, 1, 2), normals=(Vector3.ZERO,) * 3)
        with self.assertRaises(ValueError):
            MeshData((Vector3(math.nan, 0, 0),), (0, 0, 0))

    def test_bounds_and_flattened_data(self):
        mesh = create_plane(4)
        self.assertEqual(mesh.bounds.minimum, Vector3(-2, 0, -2))
        self.assertEqual(mesh.bounds.maximum, Vector3(2, 0, 2))
        self.assertEqual(mesh.bounds.center, Vector3.ZERO)
        self.assertEqual(len(mesh.flattened_positions()), mesh.vertex_count * 3)
        self.assertEqual(len(mesh.flattened_normals()), mesh.vertex_count * 3)
        self.assertEqual(len(mesh.flattened_uvs()), mesh.vertex_count * 2)


class PrimitiveTests(unittest.TestCase):
    def test_cube_has_six_independent_flat_shaded_faces(self):
        mesh = create_cube(2)
        self.assertEqual(mesh.vertex_count, 24)
        self.assertEqual(mesh.triangle_count, 12)
        self.assertEqual(mesh.bounds.minimum, Vector3(-1, -1, -1))
        self.assertEqual(mesh.bounds.maximum, Vector3(1, 1, 1))
        self.assertEqual(len(set(mesh.normals)), 6)

    def test_plane_is_horizontal_and_faces_up(self):
        mesh = create_plane(6)
        self.assertEqual(mesh.vertex_count, 4)
        self.assertEqual(mesh.triangle_count, 2)
        self.assertTrue(all(normal == Vector3.UP for normal in mesh.normals))
        self.assertEqual(mesh.bounds.size, Vector3(6, 0, 6))

    def test_uv_sphere_has_valid_attributes_and_radius(self):
        mesh = create_uv_sphere(2, segments=12, rings=8)
        self.assertEqual(mesh.vertex_count, 13 * 9)
        self.assertEqual(mesh.triangle_count, 12 * 8 * 2)
        for position, normal in zip(mesh.positions, mesh.normals):
            self.assertAlmostEqual(position.length(), 2)
            self.assertAlmostEqual(normal.length(), 1)
        self.assertEqual(len(mesh.uvs), mesh.vertex_count)

    def test_cylinder_has_closed_surface_and_valid_normals(self):
        mesh = create_cylinder(radius=2, height=3, segments=12)
        self.assertEqual(mesh.vertex_count, 2 * 13 + 2 + 2 * 12)
        self.assertEqual(mesh.triangle_count, 12 * 4)
        self.assertEqual(mesh.bounds.minimum, Vector3(-2, -1.5, -2))
        self.assertEqual(mesh.bounds.maximum, Vector3(2, 1.5, 2))
        self.assertEqual(len(mesh.normals), mesh.vertex_count)
        self.assertTrue(all(abs(normal.length() - 1.0) < 1e-6 for normal in mesh.normals))

    def test_primitive_parameters_are_validated(self):
        for factory in (create_cube, create_cylinder, create_plane, create_uv_sphere):
            with self.subTest(factory=factory.__name__):
                with self.assertRaises(ValueError):
                    factory(0)
        with self.assertRaises(ValueError):
            create_uv_sphere(1, segments=2)
        with self.assertRaises(ValueError):
            create_uv_sphere(1, rings=1)


class MeshComponentTests(unittest.TestCase):
    def test_mesh_component_attaches_to_scene_object(self):
        mesh = create_cube()
        component = MeshComponent(mesh)
        obj = GameObject("Cube")
        self.assertIs(obj.add_component(component), component)
        self.assertIs(component.game_object, obj)
        self.assertIs(component.mesh, mesh)

    def test_mesh_component_rejects_wrong_type(self):
        with self.assertRaises(TypeError):
            MeshComponent("cube")


if __name__ == "__main__":
    unittest.main()
