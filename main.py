"""Point d'entrée de HORROR ENGINE. Lancement : python main.py."""
from __future__ import annotations
import logging
from engine.core import Engine, EngineConfig
from engine.audio import AudioSystem
from engine.physics import BoxColliderComponent, PhysicsSystem, RigidBodyComponent
from engine.gameplay.components import InteractableComponent, PlayerControllerComponent
from engine.gameplay.system import PlayerControllerSystem
from engine.core.engine import configure_logging
from engine.editor import EditorState, EditorUISystem, ViewportSystem
from engine.geometry import MeshComponent, create_cube, create_plane, create_uv_sphere
from engine.math import Transform, Vector3
from engine.scene import DirectionalLightComponent, GameObject, Scene, SceneSystem

def create_demo_scene() -> Scene:
    """Construit une scène de démonstration pour le viewport."""
    scene = Scene("Scène de démonstration")
    floor = GameObject("Sol", Transform(position=Vector3(0, -0.8, 0)))
    floor.add_component(MeshComponent(create_plane(20.0)))
    floor.add_component(BoxColliderComponent(Vector3(20.0, 0.2, 20.0)))
    scene.add_object(floor)
    cube = GameObject("Cube", Transform(position=Vector3(-3.0, 2.0, 0)))
    cube.add_component(MeshComponent(create_cube(1.5)))
    cube.add_component(BoxColliderComponent(Vector3(1.5, 1.5, 1.5)))
    cube.add_component(RigidBodyComponent(mass=2.0, restitution=0.18))
    scene.add_object(cube)
    sphere = GameObject("Sphère", Transform(position=Vector3(2.2, 0, 0)))
    sphere.add_component(MeshComponent(create_uv_sphere(0.75, 24, 16)))
    scene.add_object(sphere)
    player = GameObject("Joueur FPS", Transform(position=Vector3(0, 0.2, 5)))
    player.add_component(BoxColliderComponent(Vector3(0.6, 1.8, 0.6)))
    player.add_component(RigidBodyComponent(mass=70.0, restitution=0.0, friction=0.85, linear_damping=0.0))
    player.add_component(PlayerControllerComponent())
    scene.add_object(player)

    door = GameObject("Porte interactive", Transform(position=Vector3(0, 0.2, 0)))
    door.add_component(MeshComponent(create_cube(1.0)))
    door.transform.scale = Vector3(1.0, 2.0, 0.16)
    door.add_component(BoxColliderComponent(Vector3.ONE))
    door.add_component(InteractableComponent("Ouvrir la porte", max_distance=2.8, action="toggle_door"))
    scene.add_object(door)

    sun = GameObject("Lumière directionnelle")
    sun.add_component(DirectionalLightComponent())
    scene.add_object(sun)
    return scene

def main() -> int:
    """Configure et démarre le noyau, la scène et l'éditeur complet."""
    configure_logging()
    logger = logging.getLogger("horror_engine")
    config = EngineConfig(title="HORROR ENGINE — Éditeur 3D", width=1280, height=720,
                          target_fps=144, resizable=True, vsync=True)
    try:
        engine = Engine(config)
        scene_system = SceneSystem(create_demo_scene())
        editor_state = EditorState(scene_system)
        engine.register_system(scene_system)
        physics_system = PhysicsSystem(scene_system)
        engine.register_system(physics_system)
        viewport = ViewportSystem(scene_system, state=editor_state)
        player_system = PlayerControllerSystem(scene_system, physics_system, viewport)
        engine.register_system(player_system)
        audio_system = AudioSystem(scene_system, listener_provider=lambda: viewport.camera)
        engine.register_system(audio_system)
        engine.register_system(viewport)
        engine.register_system(EditorUISystem(scene_system, editor_state, audio_system=audio_system, physics_system=physics_system, player_system=player_system))
        engine.run()
        return 0
    except Exception as error:
        logger.critical("Le moteur n'a pas pu démarrer : %s", error, exc_info=True)
        return 1

if __name__ == "__main__":
    raise SystemExit(main())
