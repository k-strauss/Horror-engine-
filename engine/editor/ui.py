"""Interface de l'éditeur : hiérarchie, inspecteur, outils et fichiers de scène."""
from __future__ import annotations
import logging
from pathlib import Path
import imgui
import pygame
from engine.audio import AudioSystem
from engine.physics import BoxColliderComponent, PhysicsSystem, RigidBodyComponent
from engine.gameplay.components import InteractableComponent, PlayerControllerComponent
from engine.gameplay.ai_components import HealthComponent, MonsterAIComponent
from engine.gameplay.ai_system import MonsterAISystem
from engine.gameplay.inventory import InventoryComponent, ItemPickupComponent, LockedDoorComponent
from engine.gameplay.system import PlayerControllerSystem
from .imgui_backend import CoreProfilePygameRenderer
from engine.core.system import EngineSystem
from engine.geometry import MeshComponent
from engine.material import Material
from .object_factory import create_editor_object
from engine.math import Quaternion, Transform, Vector3
from engine.scene import AudioSourceComponent, DirectionalLightComponent, GameObject, PointLightComponent, SceneSerializer, SceneSystem
from engine.assets import AssetDatabase, AssetResolver, GltfImporter
from engine.project import ProjectManager
from .editor_state import EditorState

LOGGER = logging.getLogger("horror_engine.editor.ui")


class EditorUISystem(EngineSystem):
    """Affiche les panneaux de hiérarchie, d'inspection et de gestion de scène."""
    name = "editor_ui"
    priority = 300

    def __init__(self, scene_system: SceneSystem, state: EditorState, audio_system: AudioSystem | None = None, physics_system: PhysicsSystem | None = None, player_system: PlayerControllerSystem | None = None, ai_system: MonsterAISystem | None = None) -> None:
        if not isinstance(scene_system, SceneSystem) or not isinstance(state, EditorState):
            raise TypeError("EditorUISystem attend un SceneSystem et un EditorState.")
        self.scene_system = scene_system
        self.state = state
        self.audio_system = audio_system
        self.physics_system = physics_system
        self.player_system = player_system
        self.ai_system = ai_system
        self._music_path = ""
        self.backend: CoreProfilePygameRenderer | None = None
        self._context = None
        self._initialized = False
        self._new_object_index = sum(1 for _ in scene_system.active_scene.iter_objects())
        self._scene_path = "projects/ma_scene.json"
        self._file_status = "Aucun fichier chargé"
        self._project_location = "projects"
        self._project_name = "HorrorProject"
        self._project_manifest = ""
        self._project = None
        self._asset_database: AssetDatabase | None = None
        self._asset_resolver: AssetResolver | None = None
        self._project_status = "Aucun projet ouvert — mode scène autonome"
        self._model_import_path = ""

    def initialize(self, engine) -> None:
        self._context = imgui.create_context()
        io = imgui.get_io()
        io.ini_file_name = None
        surface = pygame.display.get_surface()
        if surface is not None:
            io.display_size = surface.get_size()
        self.backend = CoreProfilePygameRenderer()
        self._initialized = True
        LOGGER.info("Interface de l'éditeur initialisée.")

    def handle_event(self, event) -> None:
        if self.backend is not None:
            self.backend.process_event(event)

    def update(self, delta_time: float) -> None:
        if self.backend is not None:
            self.backend.process_inputs()
            imgui.new_frame()

    def _save_scene(self) -> None:
        try:
            path = SceneSerializer.save(self.scene_system.active_scene, self._scene_path)
            self._scene_path = str(path)
            self._file_status = f"Sauvegardé : {path}"
            LOGGER.info("Scène sauvegardée : %s", path)
        except (OSError, TypeError, ValueError) as error:
            self._file_status = f"Erreur de sauvegarde : {error}"
            LOGGER.exception("Impossible de sauvegarder la scène.")

    def _load_scene(self) -> None:
        try:
            scene = SceneSerializer.load(self._scene_path)
            if self._asset_resolver is not None:
                report = self._asset_resolver.resolve_scene(scene)
                if report.unresolved:
                    self._project_status = f"Références d'assets non résolues : {len(report.unresolved)}"
            self.scene_system.set_active_scene(scene)
            self.state.select(None)
            self._new_object_index = sum(1 for _ in scene.iter_objects())
            self._file_status = f"Chargé : {self._scene_path}"
            LOGGER.info("Scène chargée : %s", self._scene_path)
        except (OSError, TypeError, ValueError) as error:
            self._file_status = f"Erreur de chargement : {error}"
            LOGGER.exception("Impossible de charger la scène.")

    def _create_project(self) -> None:
        try:
            project = ProjectManager.create(self._project_location, self._project_name)
            assets = AssetDatabase(project.root)
            assets.scan()
            self._project = project
            self._asset_database = assets
            self._asset_resolver = AssetResolver(assets)
            self._project_manifest = str(project.manifest_path)
            self._scene_path = str(project.resolve(project.default_scene))
            SceneSerializer.save(self.scene_system.active_scene, self._scene_path)
            self._project_status = f"Projet créé : {project.root}"
            self._file_status = f"Scène initiale créée : {self._scene_path}"
        except (OSError, TypeError, ValueError) as error:
            self._project_status = f"Erreur projet : {error}"
            LOGGER.exception("Impossible de créer le projet.")

    def _open_project(self) -> None:
        try:
            project = ProjectManager.open(self._project_manifest)
            assets = AssetDatabase(project.root)
            assets.scan()
            self._project = project
            self._asset_database = assets
            self._asset_resolver = AssetResolver(assets)
            self._project_manifest = str(project.manifest_path)
            scene_path = project.resolve(project.default_scene)
            if scene_path.is_file():
                scene = SceneSerializer.load(scene_path)
                report = self._asset_resolver.resolve_scene(scene)
                if report.unresolved:
                    self._project_status = f"Projet ouvert avec {len(report.unresolved)} référence(s) d'asset non résolue(s)"
                self.scene_system.set_active_scene(scene)
                self.state.select(None)
                self._new_object_index = sum(1 for _ in scene.iter_objects())
                self._file_status = f"Scène du projet chargée : {scene_path}"
            else:
                SceneSerializer.save(self.scene_system.active_scene, scene_path)
                self._file_status = f"Scène initiale créée : {scene_path}"
            self._scene_path = str(scene_path)
            unresolved_count = len(report.unresolved) if scene_path.is_file() else 0
            self._project_status = f"Projet ouvert : {project.root} ({unresolved_count} référence(s) non résolue(s))"
        except (OSError, TypeError, ValueError, KeyError) as error:
            self._project_status = f"Erreur ouverture projet : {error}"
            LOGGER.exception("Impossible d'ouvrir le projet.")

    def _refresh_assets(self) -> None:
        if self._asset_database is None:
            return
        try:
            records = self._asset_database.scan()
            report = self._asset_resolver.resolve_scene(self.scene_system.active_scene) if self._asset_resolver is not None else None
            reloaded = report.resolved if report is not None else 0
            unresolved = len(report.unresolved) if report is not None else 0
            self._project_status = f"Index actualisé : {len(records)} asset(s), {reloaded} maillage(s) résolu(s), {unresolved} erreur(s)"
        except (OSError, TypeError, ValueError) as error:
            self._project_status = f"Erreur index assets : {error}"
            LOGGER.exception("Impossible d'actualiser la base d'assets.")

    def _import_gltf_model(self) -> None:
        if self._project is None or self._asset_database is None:
            self._project_status = "Ouvrez ou créez un projet avant d'importer un modèle."
            return
        try:
            source = Path(self._model_import_path).expanduser().resolve()
            if source.suffix.lower() not in (".gltf", ".glb"):
                raise ValueError("Formats pris en charge : .gltf et .glb.")
            for dependency in GltfImporter.dependencies(source):
                relative_dependency = dependency.relative_to(source.parent)
                destination = Path("Models") / relative_dependency
                existing = self._project.assets_directory / destination
                if existing.exists():
                    if existing.read_bytes() != dependency.read_bytes():
                        raise FileExistsError(f"Dépendance déjà présente avec un contenu différent : {destination}")
                    continue
                self._asset_database.import_file(dependency, destination)
            record = self._asset_database.import_file(source, Path("Models") / source.name)
            imported = GltfImporter.load(self._asset_database.resolve(record.guid))
            for primitive in imported:
                self._new_object_index += 1
                obj = GameObject(f"{primitive.name}_{self._new_object_index}")
                obj.add_component(MeshComponent(
                    primitive.mesh, primitive.material, asset_guid=record.guid,
                    source_mesh_index=primitive.source_mesh_index,
                    primitive_index=primitive.primitive_index,
                ))
                self.scene_system.active_scene.add_object(obj)
            self._asset_database.scan()
            self._project_status = f"Import terminé : {len(imported)} primitive(s), GUID {record.guid}"
            LOGGER.info("Modèle glTF importé : %s (%d primitives)", source, len(imported))
        except (OSError, TypeError, ValueError, KeyError) as error:
            self._project_status = f"Erreur import modèle : {error}"
            LOGGER.exception("Impossible d'importer le modèle glTF.")

    def _draw_hierarchy(self) -> None:
        scene = self.scene_system.active_scene
        imgui.set_next_window_position(10, 10, condition=imgui.ONCE)
        imgui.set_next_window_size(250, 500, condition=imgui.ONCE)
        imgui.begin("Hiérarchie", True)
        imgui.text(scene.name)
        imgui.separator()
        imgui.text("PROJET")
        changed, location = imgui.input_text("Dossier parent", self._project_location, 220)
        if changed:
            self._project_location = location
        changed, project_name = imgui.input_text("Nom projet", self._project_name, 100)
        if changed:
            self._project_name = project_name
        if imgui.button("Créer projet"):
            self._create_project()
        imgui.same_line()
        changed, manifest = imgui.input_text("Manifeste / dossier projet", self._project_manifest, 260)
        if changed:
            self._project_manifest = manifest
        if imgui.button("Ouvrir projet"):
            self._open_project()
        imgui.text_wrapped(self._project_status)
        if self._asset_database is not None:
            imgui.text(f"Assets indexés : {len(self._asset_database.records)}")
            if imgui.button("Actualiser la base d'assets"):
                self._refresh_assets()
            for record in self._asset_database.records[:8]:
                imgui.bullet_text(f"{record.kind} | {record.path}")
        changed, model_path = imgui.input_text("Modèle .gltf/.glb", self._model_import_path, 260)
        if changed:
            self._model_import_path = model_path
        if imgui.button("Importer le modèle dans la scène"):
            self._import_gltf_model()
        imgui.separator()

        def draw_object(obj: GameObject) -> None:
            imgui.push_id(obj.id)
            flags = imgui.TREE_NODE_DEFAULT_OPEN
            if self.state.is_selected(obj):
                flags |= imgui.TREE_NODE_SELECTED
            if not obj.children:
                flags |= imgui.TREE_NODE_LEAF
            opened = imgui.tree_node(obj.name, flags)
            if imgui.is_item_clicked():
                additive = bool(pygame.key.get_mods() & pygame.KMOD_CTRL)
                self.state.select(obj, additive=additive, toggle=additive)
            if opened:
                for child in tuple(obj.children):
                    draw_object(child)
                imgui.tree_pop()
            imgui.pop_id()

        for root in scene.root_objects:
            draw_object(root)

        imgui.separator()
        imgui.text("CRÉER UN OBJET")

        def create(kind: str) -> None:
            self._new_object_index += 1
            obj = create_editor_object(kind, self._new_object_index)
            scene.add_object(obj)
            self.state.select(obj)

        if imgui.button("+ Cube"):
            create("cube")
        imgui.same_line()
        if imgui.button("+ Sphère"):
            create("sphere")
        if imgui.button("+ Cylindre"):
            create("cylinder")
        imgui.same_line()
        if imgui.button("+ Sol"):
            create("floor")
        if imgui.button("+ Mur"):
            create("wall")
        imgui.same_line()
        if imgui.button("+ Porte"):
            create("door")
        if imgui.button("+ Lumière ponctuelle"):
            create("light")
        imgui.same_line()
        if imgui.button("+ Lumière directionnelle"):
            create("directional_light")
        if imgui.button("+ Caméra"):
            create("camera")
        if imgui.button("+ Monstre"):
            create("monster")

        if imgui.button("Supprimer la sélection") and self.state.selected_objects:
            selected = self.state.selected_objects
            for obj in selected:
                ancestor = obj.parent
                covered = False
                while ancestor is not None:
                    if self.state.is_selected(ancestor):
                        covered = True
                        break
                    ancestor = ancestor.parent
                if not covered:
                    scene.remove_object(obj, recursive=True)
            self.state.clear_selection()

        imgui.separator()
        imgui.text("FICHIERS DE SCÈNE")
        changed, path = imgui.input_text("Chemin .json", self._scene_path, 260)
        if changed:
            self._scene_path = path
        if imgui.button("Sauvegarder"):
            self._save_scene()
        imgui.same_line()
        if imgui.button("Charger"):
            self._load_scene()
        imgui.text_wrapped(self._file_status)
        imgui.end()

    def _draw_inspector(self) -> None:
        width, _ = pygame.display.get_window_size()
        imgui.set_next_window_position(max(260, width - 310), 10)
        imgui.set_next_window_size(300, 820, condition=imgui.ONCE)
        imgui.begin("Inspecteur", True)
        obj = self.state.selected
        if len(self.state.selected_objects) > 1:
            imgui.text(f"{len(self.state.selected_objects)} objets sélectionnés — édition de la cible principale")
        if obj is None:
            imgui.text_disabled("Aucun objet sélectionné")
            imgui.text_wrapped("Sélectionnez un objet dans la hiérarchie ou directement dans la vue 3D.")
            imgui.end()
            return
        changed, new_name = imgui.input_text("Nom", obj.name, 128)
        if changed and new_name.strip():
            obj.name = new_name.strip()
        changed, active = imgui.checkbox("Actif", obj.active)
        if changed:
            obj.active = active
        imgui.separator()
        imgui.text("TRANSFORMATION")
        transform = obj.transform
        changed, values = imgui.input_float3("Position", transform.position.x, transform.position.y, transform.position.z)
        if changed:
            transform.position = Vector3(*values)
        changed, values = imgui.input_float3("Échelle", transform.scale.x, transform.scale.y, transform.scale.z)
        if changed:
            transform.scale = Vector3(*(max(0.01, value) for value in values))
        q = transform.rotation
        changed, values = imgui.input_float4("Rotation quaternion", q.x, q.y, q.z, q.w)
        if changed:
            try:
                transform.rotation = Quaternion(*values).normalized()
            except (TypeError, ValueError):
                LOGGER.warning("Valeur de quaternion ignorée pour %s.", obj.name)
        imgui.separator()
        mesh_component = obj.get_component(MeshComponent)
        if mesh_component is not None:
            imgui.text("MATÉRIAU PBR")
            material = mesh_component.material
            changed, values = imgui.input_float3("Couleur RGB", *material.base_color)
            if changed:
                try:
                    material.base_color = Material._color(values, "couleur de base")
                except ValueError:
                    pass
            changed, value = imgui.slider_float("Métallique", material.metallic, 0.0, 1.0)
            if changed:
                material.metallic = value
            changed, value = imgui.slider_float("Rugosité", material.roughness, 0.04, 1.0)
            if changed:
                material.roughness = value
            changed, values = imgui.input_float3("Émission RGB", *material.emissive)
            if changed:
                try:
                    material.emissive = Material._color(values, "émission", maximum=100.0)
                except ValueError:
                    pass
            changed, texture_path = imgui.input_text("Texture albedo", material.texture_path or "", 260)
            if changed:
                material.texture_path = texture_path.strip() or None
            changed, uv_values = imgui.input_float2("Répétition UV", *material.uv_tiling)
            if changed:
                try:
                    material.uv_tiling = tuple(Material._factor(v, "tiling UV", 0.001, 1000.0) for v in uv_values)
                except ValueError:
                    pass
        point_light = obj.get_component(PointLightComponent)
        if point_light is not None:
            imgui.separator()
            imgui.text("LUMIÈRE PONCTUELLE")
            changed, values = imgui.input_float3("Couleur lumière", *point_light.color)
            if changed:
                try:
                    point_light.color = Material._color(values, "couleur lumière", maximum=100.0)
                except ValueError:
                    pass
            changed, value = imgui.input_float("Intensité lumière", point_light.intensity)
            if changed:
                point_light.intensity = max(0.0, min(100000.0, value))
            changed, value = imgui.input_float("Portée lumière", point_light.range)
            if changed:
                point_light.range = max(0.1, min(10000.0, value))
        directional_light = obj.get_component(DirectionalLightComponent)
        if directional_light is not None:
            imgui.separator()
            imgui.text("LUMIÈRE DIRECTIONNELLE")
            changed, values = imgui.input_float3("Direction lumière", *directional_light.direction.to_tuple())
            if changed:
                direction = Vector3(*values).normalized()
                if direction.length_squared() > 1e-12:
                    directional_light.direction = direction
            changed, values = imgui.input_float3("Couleur directionnelle", *directional_light.color)
            if changed:
                try:
                    directional_light.color = Material._color(values, "couleur lumière", maximum=100.0)
                except ValueError:
                    pass
            changed, value = imgui.input_float("Intensité directionnelle", directional_light.intensity)
            if changed:
                directional_light.intensity = max(0.0, min(100000.0, value))
        audio_source = obj.get_component(AudioSourceComponent)
        imgui.separator()
        imgui.text("SOURCE AUDIO 3D")
        if audio_source is None:
            if imgui.button("Ajouter une source audio"):
                obj.add_component(AudioSourceComponent())
        else:
            changed, path = imgui.input_text("Fichier audio", audio_source.sound_path, 260)
            if changed:
                try:
                    audio_source.sound_path = AudioSourceComponent._path(path)
                except ValueError:
                    pass
            changed, enabled = imgui.checkbox("Audio actif", audio_source.enabled)
            if changed:
                audio_source.enabled = enabled
            changed, volume = imgui.slider_float("Volume source", audio_source.volume, 0.0, 1.0)
            if changed:
                audio_source.volume = volume
            changed, loop = imgui.checkbox("Lecture en boucle", audio_source.loop)
            if changed:
                audio_source.loop = loop
            changed, spatial = imgui.checkbox("Spatialisation 3D", audio_source.spatial)
            if changed:
                audio_source.spatial = spatial
            imgui.text("Bus audio :")
            if imgui.radio_button("SFX", audio_source.bus == "SFX"):
                audio_source.bus = "SFX"
            imgui.same_line()
            if imgui.radio_button("Ambiance", audio_source.bus == "AMBIANCE"):
                audio_source.bus = "AMBIANCE"
            changed, distances = imgui.input_float2(
                "Distances min/max", audio_source.min_distance, audio_source.max_distance
            )
            if changed:
                try:
                    audio_source.set_distances(*distances)
                except ValueError:
                    pass
            changed, echo = imgui.slider_float("Écho WAV", audio_source.echo_amount, 0.0, 0.8)
            if changed:
                audio_source.echo_amount = echo
            changed, delay = imgui.slider_float(
                "Délai écho (ms)", float(audio_source.echo_delay_ms), 40.0, 1000.0, format="%.0f"
            )
            if changed:
                audio_source.echo_delay_ms = int(delay)
            if imgui.button("Retirer la source audio"):
                obj.remove_component(AudioSourceComponent)
        collider = obj.get_component(BoxColliderComponent)
        imgui.separator()
        imgui.text("COLLISION")
        if collider is None:
            if imgui.button("Ajouter un collider boîte"):
                obj.add_component(BoxColliderComponent())
        else:
            changed, enabled = imgui.checkbox("Collider actif", collider.enabled)
            if changed:
                collider.enabled = enabled
            changed, size = imgui.input_float3("Taille collider", *collider.size.to_tuple())
            if changed:
                try:
                    collider.size = Vector3(*size)
                except (TypeError, ValueError):
                    pass
            changed, offset = imgui.input_float3("Décalage collider", *collider.offset.to_tuple())
            if changed:
                try:
                    collider.offset = Vector3(*offset)
                except (TypeError, ValueError):
                    pass
            changed, trigger = imgui.checkbox("Déclencheur (sans poussée)", collider.is_trigger)
            if changed:
                collider.is_trigger = trigger
            if imgui.button("Retirer le collider"):
                obj.remove_component(BoxColliderComponent)

        rigidbody = obj.get_component(RigidBodyComponent)
        imgui.separator()
        imgui.text("CORPS RIGIDE")
        if rigidbody is None:
            if imgui.button("Ajouter un corps rigide"):
                obj.add_component(RigidBodyComponent())
                if obj.get_component(BoxColliderComponent) is None:
                    obj.add_component(BoxColliderComponent())
        else:
            changed, enabled = imgui.checkbox("Corps rigide actif", rigidbody.enabled)
            if changed:
                rigidbody.enabled = enabled
            changed, mass = imgui.input_float("Masse (kg)", rigidbody.mass)
            if changed:
                try:
                    rigidbody.mass = mass
                except ValueError:
                    pass
            changed, gravity = imgui.checkbox("Utiliser la gravité", rigidbody.use_gravity)
            if changed:
                rigidbody.use_gravity = gravity
            changed, kinematic = imgui.checkbox("Cinématique (piloté)", rigidbody.is_kinematic)
            if changed:
                rigidbody.is_kinematic = kinematic
            changed, restitution = imgui.slider_float("Rebond", rigidbody.restitution, 0.0, 1.0)
            if changed:
                rigidbody.restitution = restitution
            changed, friction = imgui.slider_float("Frottement", rigidbody.friction, 0.0, 1.0)
            if changed:
                rigidbody.friction = friction
            changed, damping = imgui.slider_float("Amortissement", rigidbody.linear_damping, 0.0, 5.0)
            if changed:
                rigidbody.linear_damping = damping
            changed, velocity = imgui.input_float3("Vitesse linéaire", *rigidbody.velocity.to_tuple())
            if changed:
                try:
                    rigidbody.velocity = Vector3(*velocity)
                except (TypeError, ValueError):
                    pass
            if imgui.button("Retirer le corps rigide"):
                obj.remove_component(RigidBodyComponent)
        player_component = obj.get_component(PlayerControllerComponent)
        imgui.separator()
        imgui.text("CONTRÔLEUR JOUEUR FPS")
        if player_component is None:
            if imgui.button("Ajouter un contrôleur joueur"):
                obj.add_component(PlayerControllerComponent())
                if obj.get_component(BoxColliderComponent) is None:
                    obj.add_component(BoxColliderComponent(Vector3(0.6, 1.8, 0.6)))
                if obj.get_component(RigidBodyComponent) is None:
                    obj.add_component(RigidBodyComponent(mass=70.0, linear_damping=0.0, restitution=0.0))
        else:
            changed, enabled = imgui.checkbox("Contrôleur actif", player_component.enabled)
            if changed:
                player_component.enabled = enabled
            changed, speed = imgui.input_float("Vitesse marche", player_component.walk_speed)
            if changed:
                try:
                    player_component.set_movement(speed, player_component.sprint_multiplier, player_component.jump_speed)
                except ValueError:
                    pass
            changed, sprint = imgui.input_float("Multiplicateur sprint", player_component.sprint_multiplier)
            if changed:
                try:
                    player_component.set_movement(player_component.walk_speed, sprint, player_component.jump_speed)
                except ValueError:
                    pass
            changed, jump = imgui.input_float("Puissance saut", player_component.jump_speed)
            if changed:
                try:
                    player_component.set_movement(player_component.walk_speed, player_component.sprint_multiplier, jump)
                except ValueError:
                    pass
            changed, eye = imgui.input_float("Hauteur caméra", player_component.eye_height)
            if changed:
                try:
                    player_component.set_view(eye, player_component.mouse_sensitivity, player_component.field_of_view)
                except ValueError:
                    pass
            changed, fov = imgui.input_float("Champ de vision", player_component.field_of_view)
            if changed:
                try:
                    player_component.set_view(player_component.eye_height, player_component.mouse_sensitivity, fov)
                except ValueError:
                    pass
            changed, sensitivity = imgui.input_float("Sensibilité souris", player_component.mouse_sensitivity)
            if changed:
                try:
                    player_component.set_view(player_component.eye_height, sensitivity, player_component.field_of_view)
                except ValueError:
                    pass
            changed, reach = imgui.input_float("Portée interaction joueur", player_component.interaction_distance)
            if changed:
                try:
                    player_component.set_interaction_distance(reach)
                except ValueError:
                    pass
            if imgui.button("Retirer le contrôleur joueur"):
                obj.remove_component(PlayerControllerComponent)

        interactable = obj.get_component(InteractableComponent)
        imgui.separator()
        imgui.text("INTERACTIONS")
        if interactable is None:
            if imgui.button("Rendre cet objet interactif"):
                obj.add_component(InteractableComponent())
                if obj.get_component(BoxColliderComponent) is None:
                    obj.add_component(BoxColliderComponent())
        else:
            changed, prompt = imgui.input_text("Texte interaction", interactable.prompt, 128)
            if changed:
                interactable.prompt = prompt.strip() or "Interagir"
            changed, distance = imgui.input_float("Portée interaction", interactable.max_distance)
            if changed:
                interactable.max_distance = max(0.2, min(20.0, distance))
            if imgui.button("Action : Porte" if interactable.action == "toggle_door" else "Action : Activer / désactiver"):
                interactable.action = "toggle_active" if interactable.action == "toggle_door" else "toggle_door"
            if interactable.action == "toggle_door":
                if imgui.button("Ouvrir / fermer la porte"):
                    interactable.interact()
                imgui.text("État : " + ("ouverte" if interactable.is_open else "fermée"))
            if imgui.button("Retirer l'interaction"):
                obj.remove_component(InteractableComponent)

        monster_ai = obj.get_component(MonsterAIComponent)
        imgui.separator()
        imgui.text("INTELLIGENCE ARTIFICIELLE DU MONSTRE")
        if monster_ai is None:
            if imgui.button("Ajouter une IA de monstre"):
                obj.add_component(MonsterAIComponent())
                if obj.get_component(BoxColliderComponent) is None:
                    obj.add_component(BoxColliderComponent(Vector3(.8, 1.8, .8)))
                if obj.get_component(RigidBodyComponent) is None:
                    obj.add_component(RigidBodyComponent(mass=80.0, use_gravity=False, linear_damping=.05))
        else:
            changed, enabled = imgui.checkbox("IA active", monster_ai.enabled)
            if changed: monster_ai.enabled = enabled
            changed, walk = imgui.input_float("Vitesse patrouille", monster_ai.walk_speed)
            if changed:
                try: monster_ai.walk_speed = max(.1, min(20.0, walk))
                except ValueError: pass
            changed, chase = imgui.input_float("Vitesse poursuite", monster_ai.chase_speed)
            if changed:
                try: monster_ai.chase_speed = max(.1, min(30.0, chase))
                except ValueError: pass
            changed, sight = imgui.input_float("Portée de vue", monster_ai.sight_range)
            if changed:
                try: monster_ai.sight_range = max(.5, min(100.0, sight))
                except ValueError: pass
            changed, fov = imgui.input_float("Champ de vision", monster_ai.field_of_view)
            if changed:
                try: monster_ai.field_of_view = max(1.0, min(360.0, fov))
                except ValueError: pass
            changed, hearing = imgui.input_float("Portée auditive", monster_ai.hearing_range)
            if changed:
                try: monster_ai.hearing_range = max(0.0, min(100.0, hearing))
                except ValueError: pass
            changed, attack = imgui.input_float("Portée attaque", monster_ai.attack_range)
            if changed:
                try: monster_ai.attack_range = max(.2, min(10.0, attack))
                except ValueError: pass
            imgui.text("État IA : " + monster_ai.state)
            imgui.text(f"Points de patrouille : {len(monster_ai.patrol_points)}")
            if imgui.button("Réinitialiser l'état IA"): monster_ai.reset_runtime()
            if imgui.button("Retirer l'IA"): obj.remove_component(MonsterAIComponent)
        health = obj.get_component(HealthComponent)
        imgui.separator()
        imgui.text("POINTS DE VIE")
        if health is None:
            if imgui.button("Ajouter 100 points de vie"): obj.add_component(HealthComponent(100))
        else:
            changed, maximum = imgui.input_float("Vie maximale", health.maximum)
            if changed:
                try:
                    health.maximum = max(1.0, min(100000.0, maximum))
                    health.current = min(health.current, health.maximum)
                except ValueError: pass
            changed, current = imgui.input_float("Vie actuelle", health.current)
            if changed: health.current = max(0.0, min(health.maximum, current))
            imgui.text("État : " + ("Vivant" if health.is_alive else "Éliminé"))
            if imgui.button("Retirer les points de vie"): obj.remove_component(HealthComponent)

        inventory = obj.get_component(InventoryComponent)
        imgui.separator()
        imgui.text("INVENTAIRE")
        if inventory is None:
            if imgui.button("Ajouter un inventaire"):
                obj.add_component(InventoryComponent())
        else:
            changed, slots = imgui.input_int("Emplacements", inventory.max_slots)
            if changed:
                try:
                    inventory.set_limits(max_slots=max(1, min(256, slots)))
                except ValueError as exc:
                    imgui.text_colored(str(exc), 1.0, 0.35, 0.25)
            changed, stack = imgui.input_int("Taille des piles", inventory.stack_limit)
            if changed:
                try:
                    inventory.set_limits(stack_limit=max(1, min(999, stack)))
                except ValueError as exc:
                    imgui.text_colored(str(exc), 1.0, 0.35, 0.25)
            if inventory.items:
                for item_id, quantity in sorted(inventory.items.items()):
                    imgui.bullet_text(f"{item_id} : {quantity}")
            else:
                imgui.text_disabled("Inventaire vide")
            if imgui.button("Retirer l'inventaire"): obj.remove_component(InventoryComponent)

        pickup = obj.get_component(ItemPickupComponent)
        imgui.separator()
        imgui.text("OBJET RAMASSABLE")
        if pickup is None:
            if imgui.button("Ajouter un objet ramassable"):
                obj.add_component(ItemPickupComponent("cle_laboratoire", "Clé du laboratoire"))
                if obj.get_component(BoxColliderComponent) is None:
                    obj.add_component(BoxColliderComponent(Vector3(.35, .35, .35), is_trigger=True))
        else:
            changed, item_id = imgui.input_text("ID objet", pickup.item_id, 64)
            if changed:
                try:
                    from engine.gameplay.inventory import _item_id
                    pickup.item_id = _item_id(item_id)
                except ValueError: pass
            changed, display = imgui.input_text("Nom objet", pickup.display_name, 80)
            if changed: pickup.display_name = display[:80]
            changed, quantity = imgui.input_int("Quantité objet", pickup.quantity)
            if changed: pickup.quantity = max(1, min(99999, quantity))
            if imgui.button("Retirer l'objet ramassable"): obj.remove_component(ItemPickupComponent)

        locked = obj.get_component(LockedDoorComponent)
        imgui.separator()
        imgui.text("VERROU DE PORTE")
        if locked is None:
            if imgui.button("Verrouiller avec une clé"):
                obj.add_component(LockedDoorComponent("cle_laboratoire"))
                if obj.get_component(InteractableComponent) is None:
                    obj.add_component(InteractableComponent("Ouvrir la porte", action="toggle_door"))
                if obj.get_component(BoxColliderComponent) is None:
                    obj.add_component(BoxColliderComponent())
        else:
            changed, required = imgui.input_text("Clé requise", locked.required_item_id, 64)
            if changed:
                try:
                    from engine.gameplay.inventory import _item_id
                    locked.required_item_id = _item_id(required)
                except ValueError: pass
            changed, consume = imgui.checkbox("Consommer la clé", locked.consume_key)
            if changed: locked.consume_key = consume
            changed, is_locked = imgui.checkbox("Porte verrouillée", locked.locked)
            if changed: locked.locked = is_locked
            imgui.text("État : " + ("verrouillée" if locked.locked else "déverrouillée"))
            if imgui.button("Retirer le verrou"): obj.remove_component(LockedDoorComponent)

        imgui.separator()
        imgui.text("COMPOSANTS")
        if not obj.components:
            imgui.text_disabled("Aucun composant")
        for component in obj.components:
            imgui.bullet_text(type(component).__name__)
        imgui.end()

    def _draw_tools(self) -> None:
        width, height = pygame.display.get_window_size()
        imgui.set_next_window_position(270, max(10, height - 500))
        imgui.set_next_window_size(max(300, width - 590), 485)
        imgui.begin("Outils de transformation", True, imgui.WINDOW_NO_COLLAPSE)
        if self.player_system is not None:
            if self.player_system.play_mode:
                if imgui.button("ARRÊTER LE JEU (Échap)"):
                    self.player_system.set_play_mode(False)
            else:
                if imgui.button("▶ JOUER — Mode première personne"):
                    self.player_system.set_play_mode(True)
            imgui.same_line()
            imgui.text(self.player_system.last_interaction)
        for mode, shortcut in (("Déplacer", "W"), ("Tourner", "E"), ("Échelle", "R")):
            if imgui.radio_button(f"{mode} ({shortcut})", self.state.mode == mode):
                self.state.set_mode(mode)
            imgui.same_line()
        imgui.new_line()
        if self.state.selected_objects:
            imgui.text(f"Sélection : {len(self.state.selected_objects)} objet(s)")
        imgui.text("Axe :")
        imgui.same_line()
        for axis in ("X", "Y", "Z", "XYZ"):
            if imgui.radio_button(axis, self.state.axis == axis):
                self.state.set_axis(axis)
            imgui.same_line()
        imgui.new_line()
        imgui.text("Repère :")
        imgui.same_line()
        for space in ("Local", "Monde"):
            if imgui.radio_button(space, self.state.coordinate_space == space):
                self.state.set_coordinate_space(space)
            imgui.same_line()
        imgui.new_line()
        changed, snap_enabled = imgui.checkbox("Accrochage", self.state.snap_enabled)
        if changed:
            self.state.set_snap_enabled(snap_enabled)
        imgui.same_line()
        changed, shadows_enabled = imgui.checkbox("Ombres dynamiques", self.state.shadows_enabled)
        if changed:
            self.state.set_shadows_enabled(shadows_enabled)
        imgui.same_line()
        changed, point_shadows_enabled = imgui.checkbox("Ombres ponctuelles", self.state.point_shadows_enabled)
        if changed:
            self.state.set_point_shadows_enabled(point_shadows_enabled)
        changed, environment_enabled = imgui.checkbox("Éclairage environnemental IBL", self.state.environment_enabled)
        if changed:
            self.state.set_environment_enabled(environment_enabled)
        imgui.same_line()
        changed, environment_intensity = imgui.slider_float(
            "Intensité IBL", self.state.environment_intensity, 0.0, 5.0
        )
        if changed:
            self.state.set_environment_intensity(environment_intensity)
        changed, environment_path = imgui.input_text(
            "Panorama équirectangulaire", self.state.environment_path, 260
        )
        if changed:
            self.state.environment_path = environment_path
        imgui.same_line()
        if imgui.button("Charger IBL"):
            self.state.request_environment_reload()
        imgui.text_disabled(self.state.environment_status)
        changed, skybox_enabled = imgui.checkbox("Afficher le skybox", self.state.skybox_enabled)
        if changed:
            self.state.set_skybox_enabled(skybox_enabled)
        imgui.same_line()
        changed, fog_enabled = imgui.checkbox("Brouillard atmosphérique", self.state.fog_enabled)
        if changed:
            self.state.set_fog_enabled(fog_enabled)
        changed, fog_color = imgui.input_float3("Couleur brouillard RGB", *self.state.fog_color)
        if changed:
            try:
                self.state.set_fog_color(fog_color)
            except ValueError:
                pass
        changed, fog_start = imgui.input_float("Début brouillard", self.state.fog_start)
        if changed:
            try:
                self.state.set_fog_range(fog_start, max(fog_start + 0.1, self.state.fog_end))
            except ValueError:
                pass
        changed, fog_end = imgui.input_float("Fin brouillard", self.state.fog_end)
        if changed:
            try:
                self.state.set_fog_range(self.state.fog_start, fog_end)
            except ValueError:
                pass
        imgui.separator()
        imgui.text("EFFETS VISUELS")
        changed, particles_enabled = imgui.checkbox("Particules d'ambiance", self.state.particles_enabled)
        if changed:
            self.state.set_particles_enabled(particles_enabled)
        imgui.same_line()
        changed, particle_count = imgui.slider_float(
            "Quantité", float(self.state.particle_count), 0.0, 1000.0, format="%.0f"
        )
        if changed:
            self.state.set_particle_count(int(particle_count))
        for style in ("Poussière", "Fumée", "Braises"):
            if imgui.radio_button(style, self.state.particle_style == style):
                self.state.set_particle_style(style)
            imgui.same_line()
        imgui.new_line()
        changed, postprocess_enabled = imgui.checkbox("Post-traitement", self.state.postprocess_enabled)
        if changed:
            self.state.set_postprocess_enabled(postprocess_enabled)
        changed, vignette = imgui.slider_float(
            "Vignettage", self.state.vignette_intensity, 0.0, 1.0
        )
        if changed:
            self.state.set_vignette_intensity(vignette)
        changed, grain = imgui.slider_float(
            "Grain cinématographique", self.state.film_grain_intensity, 0.0, 0.25
        )
        if changed:
            self.state.set_film_grain_intensity(grain)
        imgui.separator()
        imgui.text("PIPELINE HDR / ÉCLAIRAGE AVANCÉ")
        changed, bloom_enabled = imgui.checkbox("Bloom lumineux", self.state.bloom_enabled)
        if changed:
            self.state.set_bloom_enabled(bloom_enabled)
        changed, bloom_intensity = imgui.slider_float(
            "Intensité bloom", self.state.bloom_intensity, 0.0, 5.0
        )
        if changed:
            self.state.set_bloom_intensity(bloom_intensity)
        changed, volumetric_enabled = imgui.checkbox(
            "Brouillard volumétrique", self.state.volumetric_fog_enabled
        )
        if changed:
            self.state.set_volumetric_fog_enabled(volumetric_enabled)
        changed, fog_density = imgui.slider_float(
            "Densité volumétrique", self.state.volumetric_fog_density, 0.0, 0.5
        )
        if changed:
            self.state.set_volumetric_fog_density(fog_density)
        if self.player_system is not None and self.player_system.play_mode:
            if self.player_system.last_prompt:
                imgui.text("E — " + self.player_system.last_prompt)
            imgui.text_disabled("ZQSD / WASD : bouger | Maj : courir | Espace : sauter | E : interagir | Échap : quitter")
        imgui.separator()
        imgui.text("PHYSIQUE 3D")
        if self.physics_system is None:
            imgui.text_disabled("Système physique non connecté")
        else:
            changed, physics_enabled = imgui.checkbox("Simulation physique active", self.physics_system.enabled)
            if changed:
                self.physics_system.set_enabled(physics_enabled)
            changed, gravity = imgui.input_float3("Gravité XYZ", *self.physics_system.gravity.to_tuple())
            if changed:
                try:
                    self.physics_system.set_gravity(Vector3(*gravity))
                except (TypeError, ValueError):
                    pass
            imgui.text(f"Contacts détectés : {self.physics_system.last_step_contacts}")
            imgui.text(f"Pas fixe : {self.physics_system.fixed_timestep * 1000.0:.2f} ms")
            imgui.text_disabled("Collisions AABB | Déclencheurs | Raycasts")
        imgui.separator()
        imgui.text("MIXAGE AUDIO")
        if self.audio_system is None or not self.audio_system.available:
            imgui.text_disabled("Périphérique audio indisponible")
        else:
            changed, master = imgui.slider_float("Volume général", self.audio_system.master_volume, 0.0, 1.0)
            if changed:
                self.audio_system.set_master_volume(master)
            changed, sfx = imgui.slider_float("Volume effets", self.audio_system.bus_volumes["SFX"], 0.0, 1.0)
            if changed:
                self.audio_system.set_bus_volume("SFX", sfx)
            changed, ambience = imgui.slider_float("Volume ambiances", self.audio_system.bus_volumes["AMBIANCE"], 0.0, 1.0)
            if changed:
                self.audio_system.set_bus_volume("AMBIANCE", ambience)
            changed, music_volume = imgui.slider_float("Volume musique", self.audio_system.music_volume, 0.0, 1.0)
            if changed:
                self.audio_system.set_music_volume(music_volume)
            changed, music_path = imgui.input_text("Fichier musique", self._music_path, 260)
            if changed:
                self._music_path = music_path
            if imgui.button("Lire musique"):
                self.audio_system.play_music(self._music_path)
            imgui.same_line()
            if imgui.button("Arrêter musique"):
                self.audio_system.stop_music()
        imgui.text_disabled("Déplacement 0,25 | Rotation 15° | Échelle 0,1")
        imgui.text_disabled("Flèches / Page précédente / Page suivante : ajuster l'objet sélectionné")
        imgui.end()

    def _draw_play_overlay(self) -> None:
        width, height = pygame.display.get_window_size()
        imgui.set_next_window_position(max(0, width * 0.5 - 110), max(0, height * 0.5 - 70))
        imgui.set_next_window_size(220, 140)
        flags = imgui.WINDOW_NO_TITLE_BAR | imgui.WINDOW_NO_RESIZE | imgui.WINDOW_NO_MOVE | imgui.WINDOW_NO_BACKGROUND
        imgui.begin("Réticule et aide", False, flags)
        imgui.text("+")
        if self.player_system is not None and self.player_system.last_prompt:
            imgui.text("E — " + self.player_system.last_prompt)
        if self.player_system is not None and self.player_system.last_interaction:
            imgui.text_wrapped(self.player_system.last_interaction)
        imgui.text_disabled("ZQSD / WASD bouger | Maj courir | Espace sauter | E interagir | Échap quitter")
        inventory = self.player_system.inventory
        if inventory is not None:
            contents = ", ".join(f"{key} x{value}" for key, value in sorted(inventory.items.items()))
            imgui.text("Inventaire : " + (contents if contents else "vide"))
        imgui.end()

    def render(self) -> None:
        if not self._initialized or self.backend is None:
            return
        if self.player_system is not None and self.player_system.play_mode:
            self._draw_play_overlay()
        else:
            self.state.validate_selection()
            self._draw_hierarchy()
            self._draw_inspector()
            self._draw_tools()
        imgui.render()
        self.backend.render(imgui.get_draw_data())

    def shutdown(self) -> None:
        if self.backend is not None:
            self.backend.shutdown()
            self.backend = None
        if self._initialized and self._context is not None:
            imgui.destroy_context(self._context)
        self._context = None
        self._initialized = False
