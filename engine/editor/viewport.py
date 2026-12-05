"""Viewport 3D : caméra, sélection spatiale et rendu de la scène."""
from __future__ import annotations
import pygame
from OpenGL.GL import GL_DEPTH_TEST, glEnable
from engine.core.system import EngineSystem
from engine.geometry import MeshComponent
from engine.math import Quaternion, Vector3, Vector4
from engine.renderer import MeshRenderer
from engine.scene import SceneSystem
from .camera import EditorCamera
from .editor_state import EditorState
from .picking import ray_aabb_distance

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
        self.engine = None
        self._orbiting = False
        self._drag_axis: Vector3 | None = None
        self._drag_screen_vector = (0.0, 0.0)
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

    def _begin_gizmo_drag(self, mouse: tuple[int, int]) -> bool:
        obj = self.state.selected
        if obj is None or self.engine is None:
            return False
        center = self._project_to_screen(obj.world_position)
        if center is None:
            return False
        candidates = (Vector3.RIGHT, Vector3.UP, Vector3(0, 0, 1))
        best = None
        best_distance = 13.0
        for axis in candidates:
            endpoint = self._project_to_screen(obj.world_position + axis * 1.25)
            if endpoint is None:
                continue
            vx, vy = endpoint[0] - center[0], endpoint[1] - center[1]
            length_squared = vx * vx + vy * vy
            if length_squared <= 1e-6:
                continue
            t = max(0.0, min(1.0, ((mouse[0] - center[0]) * vx + (mouse[1] - center[1]) * vy) / length_squared))
            closest_x, closest_y = center[0] + t * vx, center[1] + t * vy
            distance = ((mouse[0] - closest_x) ** 2 + (mouse[1] - closest_y) ** 2) ** 0.5
            if distance < best_distance:
                best_distance, best = distance, (axis, (vx, vy))
        if best is None:
            return False
        self._drag_axis, self._drag_screen_vector = best
        self._drag_start_mouse = mouse
        self._drag_start_position = obj.transform.position
        self._drag_start_scale = obj.transform.scale
        self._drag_start_rotation = obj.transform.rotation
        return True

    def _update_gizmo_drag(self, mouse: tuple[int, int]) -> None:
        obj, axis = self.state.selected, self._drag_axis
        if obj is None or axis is None:
            return
        vx, vy = self._drag_screen_vector
        length_squared = vx * vx + vy * vy
        dx = mouse[0] - self._drag_start_mouse[0]
        dy = mouse[1] - self._drag_start_mouse[1]
        amount = ((dx * vx + dy * vy) / length_squared) * 1.25
        local_axis = axis
        if obj.parent is not None:
            local_axis = obj.parent.world_matrix().inverse().transform_direction(axis).normalized()
        if self.state.mode == "Déplacer":
            obj.transform.position = self._drag_start_position + local_axis * amount
        elif self.state.mode == "Tourner":
            delta = Quaternion.from_axis_angle(local_axis, amount)
            obj.transform.rotation = (delta * self._drag_start_rotation).normalized()
        elif self.state.mode == "Échelle":
            values = [self._drag_start_scale.x, self._drag_start_scale.y, self._drag_start_scale.z]
            index = 0 if axis.x else (1 if axis.y else 2)
            values[index] = max(0.01, values[index] + amount)
            obj.transform.scale = Vector3(*values)

    def handle_event(self, event) -> None:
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
        if self.state.selected is not None:
            return
        keys = pygame.key.get_pressed()
        horizontal = float(keys[pygame.K_d]) - float(keys[pygame.K_a])
        forward = float(keys[pygame.K_w]) - float(keys[pygame.K_s])
        vertical = float(keys[pygame.K_e]) - float(keys[pygame.K_q])
        if horizontal or forward or vertical:
            self.camera.move(horizontal, forward, vertical, delta_time)

    def render(self) -> None:
        if not self.engine:
            return
        width, height = self.engine.window_size
        width, height = max(1, width), max(1, height)
        view = self.camera.view_matrix()
        projection = self.camera.projection_matrix(width, height)
        self.renderer.render_grid(view, projection)

        def draw_branch(game_object) -> None:
            if not game_object.active:
                return
            component = game_object.get_component(MeshComponent)
            if component is not None and component.enabled:
                selected = self.state.is_selected_or_child(game_object)
                color = (1.0, 0.62, 0.12) if selected else (0.72, 0.76, 0.82)
                model = game_object.world_matrix()
                self.renderer.draw(component.mesh, model, view, projection, color)
                if selected:
                    outline_color = (1.0, 0.78, 0.18) if self.state.is_selected(game_object) else (0.25, 0.82, 1.0)
                    self.renderer.draw_outline(component.mesh, model, view, projection, outline_color)
            for child in tuple(game_object.children):
                draw_branch(child)

        for root in self.scene_system.active_scene.root_objects:
            draw_branch(root)
        if self.state.selected is not None:
            self.renderer.draw_gizmo(self.state.selected.world_position, view, projection)

    def shutdown(self) -> None:
        if self.engine and self.engine.initialized:
            self.renderer.shutdown()
        self.engine = None
        self._orbiting = False
