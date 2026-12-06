"""Solveur physique 3D déterministe à collisions AABB et raycasts."""
from __future__ import annotations

from dataclasses import dataclass
import math

from engine.core.system import EngineSystem
from engine.math import Vector3
from engine.scene import GameObject, SceneSystem
from .components import BoxColliderComponent, RigidBodyComponent


@dataclass(frozen=True, slots=True)
class RaycastHit:
    game_object: GameObject
    point: Vector3
    normal: Vector3
    distance: float


@dataclass(frozen=True, slots=True)
class _Body:
    obj: GameObject
    collider: BoxColliderComponent
    rigidbody: RigidBodyComponent | None
    center: Vector3
    half: Vector3

    @property
    def minimum(self) -> Vector3:
        return self.center - self.half

    @property
    def maximum(self) -> Vector3:
        return self.center + self.half


class PhysicsSystem(EngineSystem):
    """Physique à pas fixe, gravité, AABB, impulsions et requêtes de raycast.

    Version initiale volontairement robuste et pédagogique : pas de rotation
    dynamique, les boîtes restent alignées sur les axes du monde.
    """

    name = "physics"
    priority = 150

    def __init__(
        self,
        scene_system: SceneSystem,
        gravity: Vector3 = Vector3(0.0, -9.81, 0.0),
        *,
        fixed_timestep: float = 1.0 / 60.0,
        max_substeps: int = 8,
        enabled: bool = True,
    ) -> None:
        if not isinstance(scene_system, SceneSystem):
            raise TypeError("PhysicsSystem attend un SceneSystem.")
        self.scene_system = scene_system
        self.gravity = self._validate_gravity(gravity)
        self.fixed_timestep = self._positive(fixed_timestep, "Le pas fixe")
        if isinstance(max_substeps, bool) or not isinstance(max_substeps, int) or not 1 <= max_substeps <= 32:
            raise ValueError("max_substeps doit être un entier entre 1 et 32.")
        self.max_substeps = max_substeps
        self.enabled = bool(enabled)
        self._accumulator = 0.0
        self._contacts: set[tuple[str, str]] = set()
        self.last_step_contacts = 0
        self.last_broadphase_candidates = 0
        self.last_narrowphase_tests = 0
        self.dropped_time = 0.0

    @staticmethod
    def _positive(value: float, label: str) -> float:
        if isinstance(value, bool):
            raise ValueError(f"{label} doit être positif et fini.")
        result = float(value)
        if not math.isfinite(result) or result <= 0.0:
            raise ValueError(f"{label} doit être positif et fini.")
        return result

    @staticmethod
    def _validate_gravity(value: Vector3) -> Vector3:
        if not isinstance(value, Vector3) or not all(math.isfinite(v) for v in value.to_tuple()):
            raise ValueError("La gravité doit être un Vector3 fini.")
        return value

    @property
    def active_contacts(self) -> tuple[tuple[str, str], ...]:
        return tuple(sorted(self._contacts))

    def set_gravity(self, gravity: Vector3) -> None:
        self.gravity = self._validate_gravity(gravity)

    def set_enabled(self, enabled: bool) -> None:
        self.enabled = bool(enabled)
        if not self.enabled:
            self._accumulator = 0.0
            self._contacts.clear()

    def update(self, delta_time: float) -> None:
        if not self.enabled:
            return
        if isinstance(delta_time, bool) or not math.isfinite(float(delta_time)) or delta_time < 0.0:
            raise ValueError("delta_time doit être positif et fini.")
        frame_time = min(float(delta_time), 0.25)
        self._accumulator += frame_time
        steps = 0
        while self._accumulator >= self.fixed_timestep and steps < self.max_substeps:
            self.step(self.fixed_timestep)
            self._accumulator -= self.fixed_timestep
            steps += 1
        if self._accumulator >= self.fixed_timestep:
            retained = self._accumulator % self.fixed_timestep
            self.dropped_time += self._accumulator - retained
            self._accumulator = retained

    def _bodies(self) -> list[_Body]:
        bodies = []
        for obj in self.scene_system.active_scene.iter_objects():
            if not obj.active:
                continue
            collider = obj.get_component(BoxColliderComponent)
            if collider is None or not collider.enabled:
                continue
            body = obj.get_component(RigidBodyComponent)
            if body is not None and not body.enabled:
                body = None
            # AABB monde conservant l'enveloppe d'une boîte locale tournée,
            # mise à l'échelle ou héritant d'une transformation parentale.
            # Pour une base linéaire M et des demi-étendues h, l'AABB a pour
            # demi-étendues |M| * h (valeur absolue composante par composante).
            matrix = obj.world_matrix()
            rows = matrix.rows
            local_half = collider.size * 0.5
            center = matrix.transform_point(collider.offset)
            half = Vector3(
                abs(rows[0][0]) * local_half.x + abs(rows[0][1]) * local_half.y + abs(rows[0][2]) * local_half.z,
                abs(rows[1][0]) * local_half.x + abs(rows[1][1]) * local_half.y + abs(rows[1][2]) * local_half.z,
                abs(rows[2][0]) * local_half.x + abs(rows[2][1]) * local_half.y + abs(rows[2][2]) * local_half.z,
            )
            bodies.append(_Body(obj, collider, body, center, half))
        return bodies

    @staticmethod
    def _inverse_mass(body: _Body) -> float:
        if body.rigidbody is None:
            return 0.0
        return body.rigidbody.inverse_mass

    @staticmethod
    def _set_world_position(obj: GameObject, position: Vector3) -> None:
        if obj.parent is None:
            obj.transform.position = position
            return
        inverse = obj.parent.world_matrix().inverse()
        obj.transform.position = inverse.transform_point(position)

    def step(self, delta_time: float | None = None) -> int:
        dt = self.fixed_timestep if delta_time is None else self._positive(delta_time, "Le pas de simulation")
        bodies = self._bodies()
        for body in bodies:
            rb = body.rigidbody
            if rb is None or rb.is_kinematic:
                continue
            velocity = rb.velocity
            if rb.use_gravity:
                velocity = velocity + self.gravity * dt
            damping = max(0.0, 1.0 - rb.linear_damping * dt)
            rb.velocity = velocity * damping
            self._set_world_position(body.obj, body.obj.world_position + rb.velocity * dt)

        bodies = self._bodies()
        # Sweep-and-prune sur l'axe X : on ne soumet au narrow phase que les
        # paires dont les intervalles X se recouvrent. Le tri stable par ID rend
        # l'ordre des contacts reproductible entre exécutions.
        ordered = sorted(bodies, key=lambda body: (body.minimum.x, body.obj.id))
        candidates: list[tuple[_Body, _Body]] = []
        for index, first in enumerate(ordered):
            for second in ordered[index + 1:]:
                if second.minimum.x >= first.maximum.x:
                    break
                if (self._inverse_mass(first) + self._inverse_mass(second) <= 0.0
                        and not (first.collider.is_trigger or second.collider.is_trigger)):
                    continue
                candidates.append((first, second))
        self.last_broadphase_candidates = len(candidates)

        contacts: set[tuple[str, str]] = set()
        contact_count = 0
        self.last_narrowphase_tests = 0
        for first, second in candidates:
            overlap = (
                min(first.maximum.x, second.maximum.x) - max(first.minimum.x, second.minimum.x),
                min(first.maximum.y, second.maximum.y) - max(first.minimum.y, second.minimum.y),
                min(first.maximum.z, second.maximum.z) - max(first.minimum.z, second.minimum.z),
            )
            self.last_narrowphase_tests += 1
            if min(overlap) <= 0.0:
                continue
            contact_count += 1
            contacts.add(tuple(sorted((first.obj.id, second.obj.id))))
            if first.collider.is_trigger or second.collider.is_trigger:
                continue
            axis = min(range(3), key=lambda i: overlap[i])
            axes = (Vector3.RIGHT, Vector3.UP, Vector3(0.0, 0.0, 1.0))
            normal = axes[axis]
            delta = (second.center - first.center).to_tuple()[axis]
            if delta < 0.0:
                normal = -normal
            penetration = overlap[axis]
            inv_a, inv_b = self._inverse_mass(first), self._inverse_mass(second)
            total_inverse = inv_a + inv_b
            correction = normal * (penetration / total_inverse * 0.8)
            if inv_a > 0.0:
                self._set_world_position(first.obj, first.obj.world_position - correction * inv_a)
            if inv_b > 0.0:
                self._set_world_position(second.obj, second.obj.world_position + correction * inv_b)
            velocity_a = first.rigidbody.velocity if first.rigidbody else Vector3.ZERO
            velocity_b = second.rigidbody.velocity if second.rigidbody else Vector3.ZERO
            relative = (velocity_b - velocity_a).dot(normal)
            if relative < 0.0:
                restitution_a = first.rigidbody.restitution if first.rigidbody else 0.0
                restitution_b = second.rigidbody.restitution if second.rigidbody else 0.0
                restitution = min(restitution_a, restitution_b)
                impulse = -(1.0 + restitution) * relative / total_inverse
                impulse_vector = normal * impulse
                if first.rigidbody and inv_a:
                    first.rigidbody.velocity = velocity_a - impulse_vector * inv_a
                if second.rigidbody and inv_b:
                    second.rigidbody.velocity = velocity_b + impulse_vector * inv_b
                # Frottement tangent simplifié, sans modèle angulaire.
                va = first.rigidbody.velocity if first.rigidbody else Vector3.ZERO
                vb = second.rigidbody.velocity if second.rigidbody else Vector3.ZERO
                tangent_velocity = (vb - va) - normal * (vb - va).dot(normal)
                tangent = tangent_velocity.normalized()
                if tangent.length_squared() > 0.0:
                    friction_a = first.rigidbody.friction if first.rigidbody else 0.6
                    friction_b = second.rigidbody.friction if second.rigidbody else 0.6
                    friction = math.sqrt(friction_a * friction_b)
                    friction_impulse = min(tangent_velocity.length() / total_inverse, impulse * friction)
                    friction_vector = tangent * friction_impulse
                    if first.rigidbody and inv_a:
                        first.rigidbody.velocity = first.rigidbody.velocity + friction_vector * inv_a
                    if second.rigidbody and inv_b:
                        second.rigidbody.velocity = second.rigidbody.velocity - friction_vector * inv_b
        self._contacts = contacts
        self.last_step_contacts = contact_count
        return contact_count

    def raycast(
        self,
        origin: Vector3,
        direction: Vector3,
        max_distance: float = 100.0,
        *,
        include_triggers: bool = False,
        ignore_object: GameObject | None = None,
    ) -> RaycastHit | None:
        if not isinstance(origin, Vector3) or not isinstance(direction, Vector3):
            raise TypeError("L'origine et la direction du rayon doivent être des Vector3.")
        if not all(math.isfinite(v) for v in origin.to_tuple() + direction.to_tuple()):
            raise ValueError("Le rayon doit contenir des valeurs finies.")
        distance_limit = float(max_distance)
        if not math.isfinite(distance_limit) or distance_limit < 0.0:
            raise ValueError("La distance maximale doit être positive et finie.")
        ray = direction.normalized()
        if ray.length_squared() <= 1e-12:
            raise ValueError("La direction du rayon ne peut pas être nulle.")
        closest: RaycastHit | None = None
        for body in self._bodies():
            if body.obj is ignore_object:
                continue
            if body.collider.is_trigger and not include_triggers:
                continue
            t_min, t_max = 0.0, distance_limit
            hit_normal = Vector3.ZERO
            for axis, (o, d, low, high, normal_axis) in enumerate((
                (origin.x, ray.x, body.minimum.x, body.maximum.x, Vector3.RIGHT),
                (origin.y, ray.y, body.minimum.y, body.maximum.y, Vector3.UP),
                (origin.z, ray.z, body.minimum.z, body.maximum.z, Vector3(0.0, 0.0, 1.0)),
            )):
                if abs(d) <= 1e-12:
                    if o < low or o > high:
                        t_min = distance_limit + 1.0
                        break
                    continue
                t1, t2 = (low - o) / d, (high - o) / d
                near_normal = -normal_axis if d > 0.0 else normal_axis
                if t1 > t2:
                    t1, t2 = t2, t1
                if t1 > t_min:
                    t_min = t1
                    hit_normal = near_normal
                t_max = min(t_max, t2)
                if t_min > t_max:
                    break
            if t_min <= t_max and 0.0 <= t_min <= distance_limit:
                hit = RaycastHit(body.obj, origin + ray * t_min, hit_normal, t_min)
                if closest is None or hit.distance < closest.distance:
                    closest = hit
        return closest
