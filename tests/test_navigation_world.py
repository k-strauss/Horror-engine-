"""Tests de navigation multi-couches et d'invalidation dynamique."""
import unittest

from engine.gameplay.navigation_world import (
    NavigationLinkComponent, NavigationObstacleComponent,
    NavigationSurfaceComponent, NavigationWorld,
)
from engine.math import Transform, Vector3
from engine.physics import BoxColliderComponent
from engine.scene import GameObject, Scene


class NavigationWorldTests(unittest.TestCase):
    def make_floor(self, scene, name="Sol", position=Vector3(0, -0.1, 0), size=Vector3(10, .2, 10)):
        floor = GameObject(name, Transform(position=position))
        floor.add_component(BoxColliderComponent(size))
        floor.add_component(NavigationSurfaceComponent("interieur"))
        scene.add_object(floor)
        return floor

    def test_bake_builds_walkable_cells_from_marked_colliders(self):
        scene = Scene("Bake")
        self.make_floor(scene)
        world = NavigationWorld(scene, cell_size=1.0)
        self.addCleanup(world.close)
        self.assertGreater(world.node_count, 50)
        path = world.find_path(Vector3(-3.5, 0, 0.5), Vector3(3.5, 0, 0.5))
        self.assertTrue(path)
        self.assertAlmostEqual(path[-1].y, 0.0)

    def test_static_obstacle_forces_detour(self):
        scene = Scene("Obstacle")
        self.make_floor(scene)
        wall = GameObject("Armoire", Transform(position=Vector3(0, 1, 0)))
        wall.add_component(BoxColliderComponent(Vector3(1, 2, 1)))
        wall.add_component(NavigationObstacleComponent(dynamic=False))
        scene.add_object(wall)
        world = NavigationWorld(scene, cell_size=1.0, agent_radius=.1)
        self.addCleanup(world.close)
        path = world.find_path(Vector3(-3.5, 0, .5), Vector3(3.5, 0, .5))
        self.assertTrue(path)
        self.assertTrue(any(abs(point.z - .5) > 0.5 for point in path))

    def test_dynamic_obstacle_invalidates_cached_path_locally(self):
        scene = Scene("Obstacle dynamique")
        self.make_floor(scene)
        world = NavigationWorld(scene, cell_size=1.0, agent_radius=.1)
        self.addCleanup(world.close)
        start, goal = Vector3(-3.5, 0, .5), Vector3(3.5, 0, .5)
        direct = world.find_path(start, goal)
        self.assertTrue(direct)
        revision = world.revision
        world.add_dynamic_obstacle("monstre", Vector3(-.5, 0, -.5), Vector3(.5, 2, 1.5))
        self.assertGreater(world.revision, revision)
        detour = world.find_path(start, goal)
        self.assertTrue(detour)
        self.assertNotEqual(direct, detour)
        self.assertTrue(world.remove_dynamic_obstacle("monstre"))
        self.assertEqual(world.find_path(start, goal), direct)

    def test_multiple_floors_are_connected_only_by_explicit_link(self):
        scene = Scene("Etages")
        self.make_floor(scene, "Rez-de-chaussee", size=Vector3(4, .2, 4))
        self.make_floor(scene, "Etage", position=Vector3(0, 2.9, 0), size=Vector3(4, .2, 4))
        link_obj = GameObject("Escalier")
        link_obj.add_component(NavigationLinkComponent(
            Vector3(0, 0, 0), Vector3(0, 3, 0), bidirectional=True, cost=2.0
        ))
        scene.add_object(link_obj)
        world = NavigationWorld(scene, cell_size=1.0, max_step_height=.4)
        self.addCleanup(world.close)
        path = world.find_path(Vector3(-1.5, 0, -.5), Vector3(1.5, 3, -.5))
        self.assertTrue(path)
        self.assertTrue(any(point.y > 2.0 for point in path))

    def test_region_filter_restricts_path_queries(self):
        scene = Scene("Régions")
        self.make_floor(scene)
        world = NavigationWorld(scene, cell_size=1.0)
        self.addCleanup(world.close)
        start, goal = Vector3(-2.5, 0, .5), Vector3(2.5, 0, .5)
        self.assertTrue(world.find_path(start, goal))
        self.assertEqual(world.find_path(start, goal, allowed_regions="reserve"), [])

    def test_async_path_query_returns_future_result(self):
        scene = Scene("Async")
        self.make_floor(scene)
        world = NavigationWorld(scene, cell_size=1.0)
        self.addCleanup(world.close)
        result = world.find_path_async(Vector3(-2.5, 0, .5), Vector3(2.5, 0, .5)).result(timeout=3)
        self.assertTrue(result)

    def test_rebuild_updates_geometry_and_clears_cache(self):
        scene = Scene("Rebuild")
        floor = self.make_floor(scene)
        world = NavigationWorld(scene, cell_size=1.0)
        self.addCleanup(world.close)
        before = world.node_count
        floor.get_component(BoxColliderComponent).size = Vector3(4, .2, 4)
        after = world.rebuild()
        self.assertGreater(before, after)
        self.assertEqual(after, world.node_count)

    def test_navigation_components_round_trip_in_scene_v9(self):
        from engine.scene.serialization import SceneSerializer
        scene = Scene("Navigation")
        floor = self.make_floor(scene)
        floor.get_component(NavigationSurfaceComponent).max_slope_degrees = 32.0
        obstacle = GameObject("Obstacle")
        obstacle.add_component(BoxColliderComponent())
        obstacle.add_component(NavigationObstacleComponent(dynamic=False))
        scene.add_object(obstacle)
        link = GameObject("Lien")
        link.add_component(NavigationLinkComponent(Vector3.ZERO, Vector3.UP, link_id="porte"))
        scene.add_object(link)
        data = SceneSerializer.to_dict(scene)
        self.assertEqual(data["version"], 10)
        restored = SceneSerializer.from_dict(data)
        restored_floor = restored.find_by_name("Sol")[0]
        self.assertEqual(restored_floor.get_component(NavigationSurfaceComponent).max_slope_degrees, 32.0)
        self.assertFalse(restored.find_by_name("Obstacle")[0].get_component(NavigationObstacleComponent).dynamic)
        self.assertEqual(restored.find_by_name("Lien")[0].get_component(NavigationLinkComponent).link_id, "porte")


if __name__ == "__main__":
    unittest.main()
