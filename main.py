"""Point d'entrée de HORROR ENGINE. Lancement : python main.py."""
from __future__ import annotations
import logging
from engine.core import Engine, EngineConfig
from engine.audio import AudioSystem
from engine.physics import BoxColliderComponent, PhysicsSystem, RigidBodyComponent
from engine.gameplay.components import InteractableComponent, PlayerControllerComponent
from engine.gameplay.ai_components import HealthComponent, MonsterAIComponent
from engine.gameplay.inventory import InventoryComponent, ItemPickupComponent, LockedDoorComponent
from engine.gameplay.ai_system import MonsterAISystem
from engine.gameplay.horror import HorrorDirectorSystem, HorrorLightFlickerComponent
from engine.gameplay.system import PlayerControllerSystem
from engine.core.engine import configure_logging
from engine.editor import EditorState, EditorUISystem, ViewportSystem
from engine.geometry import MeshComponent, create_cube, create_plane, create_uv_sphere
from engine.material import Material
from engine.math import Transform, Vector3
from engine.scene import DirectionalLightComponent, PointLightComponent, GameObject, Scene, SceneSystem

def create_demo_scene() -> Scene:
    """Construit une scène de démonstration avec joueur, porte et monstre."""
    scene=Scene("Scène de démonstration")
    floor=GameObject("Sol",Transform(position=Vector3(0,-.8,0)))
    floor.add_component(MeshComponent(create_plane(20.0))); floor.add_component(BoxColliderComponent(Vector3(20,.2,20))); scene.add_object(floor)
    cube=GameObject("Cube",Transform(position=Vector3(-3,2,0)))
    cube.add_component(MeshComponent(create_cube(1.5))); cube.add_component(BoxColliderComponent(Vector3(1.5,1.5,1.5))); cube.add_component(RigidBodyComponent(mass=2,restitution=.18)); scene.add_object(cube)
    sphere=GameObject("Sphère",Transform(position=Vector3(2.2,0,0))); sphere.add_component(MeshComponent(create_uv_sphere(.75,24,16))); scene.add_object(sphere)
    player=GameObject("Joueur FPS",Transform(position=Vector3(0,.2,5)))
    player.add_component(BoxColliderComponent(Vector3(.6,1.8,.6))); player.add_component(RigidBodyComponent(mass=70,restitution=0,friction=.85,linear_damping=0))
    player.add_component(PlayerControllerComponent()); player.add_component(HealthComponent(100)); player.add_component(InventoryComponent(12, 99)); scene.add_object(player)
    door=GameObject("Porte interactive",Transform(position=Vector3(0,.2,0)))
    door.add_component(MeshComponent(create_cube(1))); door.transform.scale=Vector3(1,2,.16)
    door.add_component(BoxColliderComponent(Vector3.ONE)); door.add_component(InteractableComponent("Ouvrir la porte",2.8,"toggle_door")); door.add_component(LockedDoorComponent("cle_laboratoire")); scene.add_object(door)
    key=GameObject("Clé du laboratoire",Transform(position=Vector3(0.0,0.8,3.5)))
    key.add_component(MeshComponent(create_cube(.3),Material(base_color=(.95,.72,.12),metallic=.8,roughness=.25)))
    key.add_component(BoxColliderComponent(Vector3(.4,.4,.4),is_trigger=True))
    key.add_component(ItemPickupComponent("cle_laboratoire","Clé du laboratoire"))
    scene.add_object(key)
    monster=GameObject("Monstre IA",Transform(position=Vector3(4,0,-2)))
    monster.add_component(MeshComponent(create_uv_sphere(.65,20,14),Material(base_color=(.32,.055,.045),roughness=.9)))
    monster.add_component(BoxColliderComponent(Vector3(.8,1.6,.8)))
    monster.add_component(RigidBodyComponent(mass=80,use_gravity=False,linear_damping=.05))
    monster.add_component(MonsterAIComponent(patrol_points=[Vector3(4,0,-2),Vector3(4,0,2),Vector3(2,0,2)]))
    monster.add_component(HealthComponent(150)); scene.add_object(monster)
    sun=GameObject("Lumière directionnelle"); sun.add_component(DirectionalLightComponent()); scene.add_object(sun)
    horror_lamp=GameObject("Lampe vacillante",Transform(position=Vector3(-2,2,-1)))
    horror_lamp.add_component(PointLightComponent((1.0,.48,.22),12.0,10.0))
    horror_lamp.add_component(HorrorLightFlickerComponent(strength=.32,frequency=8.5,seed=23))
    scene.add_object(horror_lamp)
    return scene

def main() -> int:
    configure_logging(); logger=logging.getLogger("horror_engine")
    config=EngineConfig(title="HORROR ENGINE — Éditeur 3D",width=1280,height=720,target_fps=144,resizable=True,vsync=True)
    try:
        engine=Engine(config); scene_system=SceneSystem(create_demo_scene()); editor_state=EditorState(scene_system)
        engine.register_system(scene_system)
        physics_system=PhysicsSystem(scene_system); engine.register_system(physics_system)
        viewport=ViewportSystem(scene_system,state=editor_state)
        player_system=PlayerControllerSystem(scene_system,physics_system,viewport); engine.register_system(player_system)
        ai_system=MonsterAISystem(scene_system,physics_system); player_system.noise_reporter=ai_system.report_noise
        engine.register_system(ai_system)
        engine.register_system(HorrorDirectorSystem(scene_system, ai_system, renderer=viewport.renderer, audio_system=audio_system))
        audio_system=AudioSystem(scene_system,listener_provider=lambda:viewport.camera); engine.register_system(audio_system)
        engine.register_system(viewport)
        engine.register_system(EditorUISystem(scene_system,editor_state,audio_system=audio_system,physics_system=physics_system,player_system=player_system,ai_system=ai_system))
        engine.run(); return 0
    except Exception as error:
        logger.critical("Le moteur n'a pas pu démarrer : %s",error,exc_info=True); return 1

if __name__=="__main__": raise SystemExit(main())
