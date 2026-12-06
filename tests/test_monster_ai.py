"""Tests unitaires de l'IA, A* et santé."""
import unittest
from engine.gameplay import HealthComponent, MonsterAIComponent, NavigationGrid, PlayerControllerComponent
from engine.gameplay.ai_system import MonsterAISystem
from engine.math import Transform, Vector3
from engine.physics import BoxColliderComponent, PhysicsSystem, RigidBodyComponent
from engine.scene import GameObject, Scene, SceneSystem

class MonsterAITests(unittest.TestCase):
    def setUp(self):
        self.scene=Scene("IA"); self.scenes=SceneSystem(self.scene); self.physics=PhysicsSystem(self.scenes)
        self.grid=NavigationGrid(Vector3(-5,0,-5),10,10)
        self.system=MonsterAISystem(self.scenes,self.physics,self.grid)
    def add_player(self,pos):
        o=GameObject("Joueur",Transform(position=pos)); o.add_component(PlayerControllerComponent()); o.add_component(HealthComponent())
        o.add_component(BoxColliderComponent(Vector3(.6,1.8,.6))); o.add_component(RigidBodyComponent(use_gravity=False,is_kinematic=True)); self.scene.add_object(o); return o
    def add_monster(self,pos=Vector3.ZERO,**kwargs):
        o=GameObject("Monstre",Transform(position=pos)); o.add_component(MonsterAIComponent(**kwargs))
        o.add_component(BoxColliderComponent(Vector3(.8,1.8,.8))); o.add_component(RigidBodyComponent(use_gravity=False,is_kinematic=True)); self.scene.add_object(o); return o
    def test_health_clamps_damage_and_healing(self):
        h=HealthComponent(50); self.assertEqual(h.damage(80),50); self.assertFalse(h.is_alive); h.heal(10); self.assertEqual(h.current,10)
    def test_ai_validation(self):
        with self.assertRaises(ValueError): MonsterAIComponent(chase_speed=0)
        with self.assertRaises(ValueError): MonsterAIComponent(field_of_view=400)
        with self.assertRaises(ValueError): MonsterAIComponent(patrol_points=[(1,2,3)])
    def test_astar_routes_around_obstacle(self):
        g=NavigationGrid(Vector3.ZERO,5,5)
        for z in range(4): g.set_blocked(2,z)
        path=g.find_path(Vector3(.5,0,.5),Vector3(4.5,0,.5))
        self.assertTrue(path); self.assertTrue(all(g.world_to_cell(p) not in g.blocked for p in path))
        self.assertEqual(g.world_to_cell(path[-1]),(4,0))
    def test_astar_rejects_blocked_goal(self):
        g=NavigationGrid(Vector3.ZERO,3,3); g.set_blocked(2,2)
        self.assertEqual(g.find_path(Vector3(.5,0,.5),Vector3(2.5,0,2.5)),[])
    def test_noise_detection(self):
        m=self.add_monster(hearing_range=20); self.add_player(Vector3(4,0,0))
        self.system.report_noise(Vector3(4,0,0)); self.system.update(.1)
        self.assertIn(m.get_component(MonsterAIComponent).state,("suspicion","chase"))
        with self.assertRaises(ValueError): self.system.report_noise(Vector3.ZERO,2)
    def test_persistent_noise_advances_from_suspicion_to_search(self):
        monster = self.add_monster(hearing_range=20)
        self.add_player(Vector3(4, 0, 0))
        self.system.report_noise(Vector3(4, 0, 0), loudness=1.0)
        self.system.update(0.1)
        ai = monster.get_component(MonsterAIComponent)
        self.assertEqual(ai.state, "suspicion")
        for _ in range(8):
            self.system.update(0.1)
        self.assertEqual(ai.state, "search")

    def test_sound_is_attenuated_by_occluding_wall(self):
        monster = self.add_monster(hearing_range=20, hearing_occlusion=0.0)
        self.add_player(Vector3(4, 0, 0))
        wall = GameObject("Mur", Transform(position=Vector3(2, 0, 0)))
        wall.add_component(BoxColliderComponent(Vector3(0.5, 3.0, 4.0)))
        self.scene.add_object(wall)
        self.system.report_noise(Vector3(4, 0, 0), loudness=1.0)
        self.system.update(0.1)
        self.assertEqual(monster.get_component(MonsterAIComponent).state, "patrol")

    def test_visual_detection_and_chase(self):
        m=self.add_monster(); self.add_player(Vector3(0,0,-3)); self.system.update(.1)
        self.assertEqual(m.get_component(MonsterAIComponent).state,"chase")
    def test_attack_and_cooldown(self):
        m=self.add_monster(attack_range=2,field_of_view=360); p=self.add_player(Vector3(0,0,-1))
        self.system.update(.1); h=p.get_component(HealthComponent); self.assertLess(h.current,100)
        current=h.current; self.system.update(.1); self.assertEqual(h.current,current)
    def test_attacking_monster_resumes_search_when_player_disappears(self):
        monster=self.add_monster(attack_range=2,field_of_view=360)
        self.add_player(Vector3(0,0,-1))
        self.system.update(.1)
        ai=monster.get_component(MonsterAIComponent)
        self.assertEqual(ai.state,"attack")
        ai.sight_range=.5
        self.system.update(.1)
        self.assertEqual(ai.state,"search")
    def test_missing_player_is_safe(self):
        self.add_monster(); self.system.update(.1); self.assertEqual(self.system.monsters_updated,0)

if __name__=="__main__": unittest.main()
