"""Viewport 3D : caméra, sélection spatiale et rendu de la scène."""
from __future__ import annotations
import pygame
from OpenGL.GL import GL_DEPTH_TEST, glEnable
from engine.core.system import EngineSystem
from engine.geometry import MeshComponent
from engine.math import Quaternion, Vector3, Vector4
from engine.renderer import MeshRenderer
from engine.renderer.effects import ParticleSystem
from engine.renderer.shadows import directional_shadow_matrix
from engine.scene import DirectionalLightComponent, PointLightComponent, SceneSystem
from .camera import EditorCamera
from .editor_state import EditorState
from .picking import ray_aabb_distance
from .gizmo_math import GizmoMath

class ViewportSystem(EngineSystem):
    """Affiche la scène et pilote caméra, picking et outils clavier."""
    name = "viewport"
    priority = 200

    def __init__(self, scene_system: SceneSystem, camera: EditorCamera | None = None,
                 renderer: MeshRenderer | None = None, state: EditorState | None = None) -> None:
        if not isinstance(scene_system, SceneSystem):
            raise TypeError("ViewportSystem attend un SceneSystem.")
        self.scene_system = scene_system
        self.camera = camera or EditorCamera()
        self.renderer = renderer or MeshRenderer()
        self.state = state or EditorState(scene_system)
        self.particles = ParticleSystem()
        self.engine = None
        self.play_mode = False
        self._orbiting = False
        self._drag_axis: Vector3 | None = None
        self._drag_axis_name: str | None = None
        self._drag_screen_vector = (0.0, 0.0)
        self._drag_center_screen = (0.0, 0.0)
        self._drag_mode = "Déplacer"
        self._drag_start_mouse = (0, 0)
        self._drag_start_position = Vector3.ZERO
        self._drag_start_scale = Vector3.ONE
        self._drag_start_rotation = Quaternion()

    def initialize(self, engine) -> None:
        self.engine = engine
        glEnable(GL_DEPTH_TEST)
        self.renderer.initialize()

    def _pick(self, mouse_x: int, mouse_y: int) -> None:
        width, height = self.engine.window_size
        # Les panneaux latéraux et la barre inférieure ne font pas partie du viewport.
        if mouse_x < 260 or mouse_x > width - 310 or mouse_y > height - 90:
            return
        ndc_x = (2.0 * mouse_x / width) - 1.0
        ndc_y = 1.0 - (2.0 * mouse_y / height)
        view_projection = self.camera.projection_matrix(width, height) @ self.camera.view_matrix()
        inverse = view_projection.inverse()
        far_clip = inverse.transform_vector4(Vector4(ndc_x, ndc_y, 1.0, 1.0))
        if abs(far_clip.w) <= 1e-12:
            return
        far_point = Vector3(far_clip.x / far_clip.w, far_clip.y / far_clip.w, far_clip.z / far_clip.w)
        origin = self.camera.position
        direction = (far_point - origin).normalized()
        nearest = None
        nearest_distance = float("inf")
        for obj in self.scene_system.active_scene.iter_objects():
            if not obj.active:
                continue
            component = obj.get_component(MeshComponent)
            if component is None or not component.enabled:
                continue
            bounds = component.mesh.bounds
            world = obj.world_matrix()
            corners = [
                world.transform_point(Vector3(x, y, z))
                for x in (bounds.minimum.x, bounds.maximum.x)
                for y in (bounds.minimum.y, bounds.maximum.y)
                for z in (bounds.minimum.z, bounds.maximum.z)
            ]
            minimum = Vector3(*(min(p.to_tuple()[i] for p in corners) for i in range(3)))
            maximum = Vector3(*(max(p.to_tuple()[i] for p in corners) for i in range(3)))
            distance = ray_aabb_distance(origin, direction, minimum, maximum)
            if distance is not None and distance < nearest_distance:
                nearest, nearest_distance = obj, distance
        additive = bool(pygame.key.get_mods() & pygame.KMOD_CTRL)
        self.state.select(nearest, additive=additive, toggle=additive)

    def _project_to_screen(self, point: Vector3) -> tuple[float, float] | None:
        width, height = self.engine.window_size
        vp = self.camera.projection_matrix(max(1, width), max(1, height)) @ self.camera.view_matrix()
        clip = vp.transform_vector4(Vector4(point.x, point.y, point.z, 1.0))
        if clip.w <= 1e-8:
            return None
        ndc_x, ndc_y = clip.x / clip.w, clip.y / clip.w
        return ((ndc_x + 1.0) * 0.5 * width, (1.0 - ndc_y) * 0.5 * height)

    def _gizmo_axes(self, obj) -> dict[str, Vector3]:
        """Construit les axes du gizmo dans le repère choisi."""
        basis = {
            "X": Vector3.RIGHT,
            "Y": Vector3.UP,
            "Z": Vector3(0, 0, 1),
        }
        if self.state.coordinate_space == "Monde" and self.state.mode != "Échelle":
            return basis
        world = obj.world_matrix()
        return {
            name: world.transform_direction(axis).normalized()
            for name, axis in basis.items()
        }

    def _begin_gizmo_drag(self, mouse: tuple[int, int]) -> bool:
        obj = self.state.selected
        if obj is None or self.engine is None:
            return False
        width, height = self.engine.window_size
        if mouse[0] < 260 or mouse[0] > width - 310 or mouse[1] > height - 90:
            return False
        center = self._project_to_screen(obj.world_position)
        if center is None:
            return False
        axes = self._gizmo_axes(obj)
        endpoints = {
            name: self._project_to_screen(obj.world_position + axis * 1.25)
            for name, axis in axes.items()
        }
        allowed = ("X", "Y", "Z") if self.state.axis == "XYZ" else (self.state.axis,)
        best = GizmoMath.closest_axis(
            mouse, center, endpoints, threshold=14.0, allowed=allowed
        )
        if best is None:
            return False
        self._drag_axis_name, self._drag_screen_vector = best
        self._drag_axis = axes[self._drag_axis_name]
        self._drag_center_screen = center
        self._drag_mode = self.state.mode
        self._drag_start_mouse = mouse
        self._drag_start_position = obj.transform.position
        self._drag_start_scale = obj.transform.scale
        self._drag_start_rotation = obj.transform.rotation
        return True

    def _update_gizmo_drag(self, mouse: tuple[int, int]) -> None:
        obj, axis = self.state.selected, self._drag_axis
        if obj is None or axis is None or self._drag_axis_name is None:
            return
        amount = GizmoMath.projected_amount(
            self._drag_start_mouse, mouse, self._drag_screen_vector, 1.25
        )
        if self._drag_mode == "Déplacer":
            amount = GizmoMath.snapped(amount, self.state.snap_translate, self.state.snap_enabled)
            world_delta = axis * amount
            local_delta = world_delta
            if obj.parent is not None:
                local_delta = obj.parent.world_matrix().inverse().transform_direction(world_delta)
            obj.transform.position = self._drag_start_position + local_delta
        elif self._drag_mode == "Tourner":
            angle = GizmoMath.rotation_delta(
                self._drag_center_screen, self._drag_start_mouse, mouse
            )
            if self.state.snap_enabled:
                step = self.state.snap_rotate_degrees * 3.141592653589793 / 180.0
                angle = GizmoMath.snapped(angle, step, True)
            local_axis = axis
            if obj.parent is not None:
                local_axis = obj.parent.world_matrix().inverse().transform_direction(axis).normalized()
            delta = Quaternion.from_axis_angle(local_axis, angle)
            obj.transform.rotation = (delta * self._drag_start_rotation).normalized()
        elif self._drag_mode == "Échelle":
            factor = GizmoMath.scale_factor(amount, sensitivity=0.5)
            if self.state.snap_enabled:
                factor = max(0.01, 1.0 + GizmoMath.snapped(factor - 1.0, self.state.snap_scale, True))
            values = [
                self._drag_start_scale.x,
                self._drag_start_scale.y,
                self._drag_start_scale.z,
            ]
            index = {"X": 0, "Y": 1, "Z": 2}[self._drag_axis_name]
            values[index] = max(0.01, min(10000.0, values[index] * factor))
            obj.transform.scale = Vector3(*values)

    def handle_event(self, event) -> None:
        if self.play_mode:
            return
        if event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1 and self.engine:
                if not self._begin_gizmo_drag(event.pos):
                    self._pick(*event.pos)
            elif event.button == 2:
                self._orbiting = True
            elif event.button == 4:
                self.camera.zoom(1.0)
            elif event.button == 5:
                self.camera.zoom(-1.0)
        elif event.type == pygame.MOUSEBUTTONUP:
            if event.button == 1:
                self._drag_axis = None
            elif event.button == 2:
                self._orbiting = False
        elif event.type == pygame.MOUSEMOTION:
            if self._orbiting:
                delta_x, delta_y = getattr(event, "rel", (0, 0))
                self.camera.orbit(delta_x, delta_y)
            elif self._drag_axis is not None:
                self._update_gizmo_drag(event.pos)
        elif event.type == pygame.MOUSEWHEEL:
            self.camera.zoom(float(event.y))
        elif event.type == pygame.KEYDOWN:
            self._handle_editor_key(event.key)

    def _handle_editor_key(self, key: int) -> None:
        if key == pygame.K_DELETE:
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
                    self.scene_system.active_scene.remove_object(obj, recursive=True)
            self.state.clear_selection()
            return
        if self.state.selected is None:
            return
        modes = {pygame.K_w: "Déplacer", pygame.K_e: "Tourner", pygame.K_r: "Échelle"}
        if key in modes:
            self.state.set_mode(modes[key])
        elif key == pygame.K_x:
            self.state.set_axis("X")
        elif key == pygame.K_y:
            self.state.set_axis("Y")
        elif key == pygame.K_z:
            self.state.set_axis("Z")
        elif key == pygame.K_t:
            self.state.set_axis("XYZ")
        elif key in (pygame.K_LEFT, pygame.K_RIGHT):
            self.state.set_axis("X")
            self.state.nudge(1 if key == pygame.K_RIGHT else -1)
        elif key in (pygame.K_UP, pygame.K_DOWN):
            self.state.set_axis("Z")
            self.state.nudge(1 if key == pygame.K_UP else -1)
        elif key in (pygame.K_PAGEUP, pygame.K_PAGEDOWN):
            self.state.set_axis("Y")
            self.state.nudge(1 if key == pygame.K_PAGEUP else -1)

    def update(self, delta_time: float) -> None:
        if not self.engine:
            return
        self.particles.update(delta_time, self.camera.position.to_tuple())
        if self.play_mode:
            return
        if self.state.selected is not None:
            return
        keys = pygame.key.get_pressed()
        horizontal = float(keys[pygame.K_d]) - float(keys[pygame.K_a])
        forward = float(keys[pygame.K_w]) - float(keys[pygame.K_s])
        vertical = float(keys[pygame.K_e]) - float(keys[pygame.K_q])
        if horizontal or forward or vertical:
            self.camera.move(horizontal, forward, vertical, delta_time)

    def _collect_lighting(self):
        """Récupère les lumières actives de la scène, sans dépendance au renderer."""
        directional = None
        points = []
        for obj in self.scene_system.active_scene.iter_objects():
            ancestor = obj.parent
            hierarchy_active = obj.active
            while ancestor is not None and hierarchy_active:
                hierarchy_active = ancestor.active
                ancestor = ancestor.parent
            if not hierarchy_active:
                continue
            direction_component = obj.get_component(DirectionalLightComponent)
            if direction_component is not None and direction_component.enabled and directional is None:
                direction = obj.world_matrix().transform_direction(direction_component.direction)
                if direction.length_squared() > 1e-12:
                    directional = (direction.normalized(), direction_component.color, direction_component.intensity)
            point_component = obj.get_component(PointLightComponent)
            if point_component is not None and point_component.enabled and len(points) < 8:
                points.append((
                    obj.world_position,
                    point_component.color,
                    point_component.intensity,
                    point_component.range,
                ))
        return directional, tuple(points)

    def render(self) -> None:
        if not self.engine:
            return
        width, height = self.engine.window_size
        width, height = max(1, width), max(1, height)
        view = self.camera.view_matrix()
        projection = self.camera.projection_matrix(width, height)
        directional_light, point_lights = self._collect_lighting()
        self.renderer.shadows_enabled = self.state.shadows_enabled
        self.renderer.environment_enabled = self.state.environment_enabled
        self.renderer.environment_intensity = self.state.environment_intensity
        self.renderer.skybox_enabled = self.state.skybox_enabled
        self.renderer.fog_enabled = self.state.fog_enabled
        self.renderer.fog_color = self.state.fog_color
        self.renderer.fog_start = self.state.fog_start
        self.renderer.fog_end = self.state.fog_end
        self.particles.set_style(self.state.particle_style)
        self.particles.set_count(self.state.particle_count)
        if self.state.environment_reload_requested:
            try:
                self.renderer.load_environment_map(self.state.environment_path)
                self.state.environment_status = f"Panorama chargé : {self.state.environment_path}"
            except (OSError, ValueError, pygame.error) as error:
                self.state.environment_status = f"Erreur environnement : {error}"
            finally:
                self.state.environment_reload_requested = False
        light_direction = (
            directional_light[0] if directional_light is not None
            else Vector3(-0.45, -0.85, -0.35).normalized()
        )
        light_space = directional_shadow_matrix(
            light_direction, self.camera.target,
            max(24.0, min(160.0, self.camera.distance * 2.5)),
        )
        shadow_instances = []

        def collect_shadow_branch(game_object) -> None:
            if not game_object.active:
                return
            component = game_object.get_component(MeshComponent)
            if component is not None and component.enabled:
                shadow_instances.append((component.mesh, game_object.world_matrix()))
            for child in tuple(game_object.children):
                collect_shadow_branch(child)

        for root in self.scene_system.active_scene.root_objects:
            collect_shadow_branch(root)
        if self.state.shadows_enabled:
            self.renderer.render_shadow_map(shadow_instances, light_space, (width, height))
        point_shadow_position = point_lights[0][0] if point_lights else None
        point_shadow_far_plane = point_lights[0][3] if point_lights else None
        if self.state.shadows_enabled and self.state.point_shadows_enabled and point_lights:
            self.renderer.render_point_shadow_map(
                shadow_instances, point_shadow_position, point_shadow_far_plane, (width, height)
            )
        self.renderer.begin_scene_capture(width, height)
        self.renderer.render_skybox(view, projection)
        self.renderer.render_grid(view, projection)

        def draw_branch(game_object) -> None:
            if not game_object.active:
                return
            component = game_object.get_component(MeshComponent)
            if component is not None and component.enabled:
                selected = self.state.is_selected_or_child(game_object)
                color = (1.0, 0.62, 0.12) if selected else (0.72, 0.76, 0.82)
                model = game_object.world_matrix()
                self.renderer.draw(
                    component.mesh, model, view, projection, color,
                    material=component.material,
                    camera_position=self.camera.position,
                    directional_light=directional_light,
                    point_lights=point_lights,
                    light_space=light_space,
                    shadows_enabled=self.state.shadows_enabled,
                    point_shadow_position=(
                        point_shadow_position if self.state.point_shadows_enabled else None
                    ),
                    point_shadow_far_plane=(
                        point_shadow_far_plane if self.state.point_shadows_enabled else None
                    ),
                )
                if selected:
                    outline_color = (1.0, 0.78, 0.18) if self.state.is_selected(game_object) else (0.25, 0.82, 1.0)
                    self.renderer.draw_outline(component.mesh, model, view, projection, outline_color)
            for child in tuple(game_object.children):
                draw_branch(child)

        for root in self.scene_system.active_scene.root_objects:
            draw_branch(root)
        if self.state.particles_enabled:
            self.renderer.render_particles(self.particles.vertex_data(), view, projection)
        self.renderer.composite_scene(
            width, height, self.engine.elapsed_time,
            (projection @ view).inverse(), self.camera.position.to_tuple(),
            light_direction.to_tuple(), self.state.fog_color,
            self.state.volumetric_fog_density,
            self.state.bloom_intensity if self.state.bloom_enabled else 0.0,
            self.state.volumetric_fog_enabled,
        )
        if self.state.postprocess_enabled:
            self.renderer.render_postprocess(
                width, height, self.engine.elapsed_time,
                self.state.vignette_intensity, self.state.film_grain_intensity,
            )
        if self.state.selected is not None:
            obj = self.state.selected
            axes = tuple(self._gizmo_axes(obj)[name] for name in ("X", "Y", "Z"))
            self.renderer.draw_gizmo(
                obj.world_position, view, projection, mode=self.state.mode, axes=axes
            )

    def shutdown(self) -> None:
        if self.engine and self.engine.initialized:
            self.renderer.shutdown()
        self.engine = None
        self._orbiting = False
