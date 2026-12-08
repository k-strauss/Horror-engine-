import {
  BoxColliderComponentData,
  GameObjectData,
  getComponent,
  getWorldTransform,
  isHierarchyActive,
  iterSceneObjects,
  RigidBodyComponentData,
  rotateVec3ByQuat,
  SceneData,
  setWorldPosition,
  Vec3,
  vec3Add,
  vec3Dot,
  vec3Length,
  vec3LengthSq,
  vec3Normalize,
  vec3Scale,
  vec3Sub,
} from "./types";

export interface RaycastHit {
  gameObject: GameObjectData;
  point: Vec3;
  normal: Vec3;
  distance: number;
}

interface PhysicsBody {
  obj: GameObjectData;
  collider: BoxColliderComponentData;
  rigidbody: RigidBodyComponentData | null;
  worldPos: Vec3;
  center: Vec3;
  half: Vec3;
  minimum: Vec3;
  maximum: Vec3;
  // Porte ouverte : ne bloque plus les déplacements mais reste visée par les raycasts.
  passable: boolean;
}

export class PhysicsSystem {
  public gravity: Vec3 = [0.0, -9.81, 0.0];
  public fixedTimestep = 1.0 / 60.0;
  public maxSubsteps = 8;
  public enabled = true;
  public lastStepContacts = 0;
  public droppedTime = 0.0;
  private accumulator = 0.0;
  public activeContacts: string[] = [];

  public update(scene: SceneData, deltaTime: number): void {
    if (!this.enabled || !Number.isFinite(deltaTime) || deltaTime <= 0) return;
    const frameTime = Math.min(deltaTime, 0.25);
    this.accumulator += frameTime;
    let steps = 0;
    while (this.accumulator >= this.fixedTimestep && steps < this.maxSubsteps) {
      this.step(scene, this.fixedTimestep);
      this.accumulator -= this.fixedTimestep;
      steps++;
    }
    if (this.accumulator >= this.fixedTimestep) {
      const retained = this.accumulator % this.fixedTimestep;
      this.droppedTime += this.accumulator - retained;
      this.accumulator = retained;
    }
  }

  private collectBodies(scene: SceneData): PhysicsBody[] {
    const bodies: PhysicsBody[] = [];
    for (const obj of iterSceneObjects(scene)) {
      if (!isHierarchyActive(scene, obj.id)) continue;
      const collider = getComponent(obj, "BoxColliderComponent");
      if (!collider || !collider.enabled) continue;
      let rb = getComponent(obj, "RigidBodyComponent") ?? null;
      if (rb && !rb.enabled) rb = null;
      const world = getWorldTransform(scene, obj.id);
      if (!world) continue;
      const scaledOffset: Vec3 = [
        collider.offset[0] * world.scale[0],
        collider.offset[1] * world.scale[1],
        collider.offset[2] * world.scale[2],
      ];
      const rotatedOffset = rotateVec3ByQuat(scaledOffset, world.rotation);
      const center = vec3Add(world.position, rotatedOffset);
      const half: Vec3 = [
        Math.abs(collider.size[0] * world.scale[0]) * 0.5,
        Math.abs(collider.size[1] * world.scale[1]) * 0.5,
        Math.abs(collider.size[2] * world.scale[2]) * 0.5,
      ];
      const interactable = getComponent(obj, "InteractableComponent");
      const passable = Boolean(
        interactable && interactable.enabled && interactable.action === "toggle_door" && interactable.isOpen,
      );
      bodies.push({
        obj,
        collider,
        rigidbody: rb,
        worldPos: world.position,
        center,
        half,
        minimum: vec3Sub(center, half),
        maximum: vec3Add(center, half),
        passable,
      });
    }
    return bodies;
  }

  private inverseMass(body: PhysicsBody): number {
    if (!body.rigidbody || body.rigidbody.isKinematic || body.rigidbody.mass <= 0) {
      return 0.0;
    }
    return 1.0 / body.rigidbody.mass;
  }

  public step(scene: SceneData, dt: number = this.fixedTimestep): number {
    let bodies = this.collectBodies(scene);
    for (const body of bodies) {
      const rb = body.rigidbody;
      if (!rb || rb.isKinematic) continue;
      let vel: Vec3 = [...rb.velocity];
      if (rb.useGravity) {
        vel = vec3Add(vel, vec3Scale(this.gravity, dt));
      }
      const damping = Math.max(0.0, 1.0 - rb.linearDamping * dt);
      rb.velocity = vec3Scale(vel, damping);
      const nextPos = vec3Add(body.worldPos, vec3Scale(rb.velocity, dt));
      setWorldPosition(scene, body.obj.id, nextPos);
    }

    bodies = this.collectBodies(scene);
    const contacts = new Set<string>();
    let contactCount = 0;
    const axes: Vec3[] = [
      [1, 0, 0],
      [0, 1, 0],
      [0, 0, 1],
    ];

    for (let i = 0; i < bodies.length; i++) {
      const first = bodies[i];
      for (let j = i + 1; j < bodies.length; j++) {
        const second = bodies[j];
        if (first.passable || second.passable) continue;
        const invA = this.inverseMass(first);
        const invB = this.inverseMass(second);
        if (invA + invB <= 0.0) continue;

        const overlap: Vec3 = [
          Math.min(first.maximum[0], second.maximum[0]) - Math.max(first.minimum[0], second.minimum[0]),
          Math.min(first.maximum[1], second.maximum[1]) - Math.max(first.minimum[1], second.minimum[1]),
          Math.min(first.maximum[2], second.maximum[2]) - Math.max(first.minimum[2], second.minimum[2]),
        ];
        if (Math.min(overlap[0], overlap[1], overlap[2]) <= 0.0) continue;

        contactCount++;
        const pairKey = first.obj.id < second.obj.id ? `${first.obj.id}:${second.obj.id}` : `${second.obj.id}:${first.obj.id}`;
        contacts.add(pairKey);

        if (first.collider.isTrigger || second.collider.isTrigger) continue;

        let axisIdx = 0;
        if (overlap[1] < overlap[axisIdx]) axisIdx = 1;
        if (overlap[2] < overlap[axisIdx]) axisIdx = 2;

        let normal: Vec3 = [...axes[axisIdx]];
        const delta = second.center[axisIdx] - first.center[axisIdx];
        if (delta < 0.0) normal = vec3Scale(normal, -1);

        const penetration = overlap[axisIdx];
        const totalInverse = invA + invB;
        const correction = vec3Scale(normal, (penetration / totalInverse) * 0.8);

        if (invA > 0.0) {
          const posA = getWorldTransform(scene, first.obj.id)?.position ?? first.worldPos;
          setWorldPosition(scene, first.obj.id, vec3Sub(posA, vec3Scale(correction, invA)));
        }
        if (invB > 0.0) {
          const posB = getWorldTransform(scene, second.obj.id)?.position ?? second.worldPos;
          setWorldPosition(scene, second.obj.id, vec3Add(posB, vec3Scale(correction, invB)));
        }

        const velA: Vec3 = first.rigidbody ? [...first.rigidbody.velocity] : [0, 0, 0];
        const velB: Vec3 = second.rigidbody ? [...second.rigidbody.velocity] : [0, 0, 0];
        const relative = vec3Dot(vec3Sub(velB, velA), normal);
        if (relative < 0.0) {
          const restA = first.rigidbody ? first.rigidbody.restitution : 0.0;
          const restB = second.rigidbody ? second.rigidbody.restitution : 0.0;
          const restitution = Math.min(restA, restB);
          const impulse = (-(1.0 + restitution) * relative) / totalInverse;
          const impulseVec = vec3Scale(normal, impulse);

          if (first.rigidbody && invA > 0) {
            first.rigidbody.velocity = vec3Sub(velA, vec3Scale(impulseVec, invA));
          }
          if (second.rigidbody && invB > 0) {
            second.rigidbody.velocity = vec3Add(velB, vec3Scale(impulseVec, invB));
          }

          const va = first.rigidbody ? first.rigidbody.velocity : ([0, 0, 0] as Vec3);
          const vb = second.rigidbody ? second.rigidbody.velocity : ([0, 0, 0] as Vec3);
          const relV = vec3Sub(vb, va);
          const tangentVel = vec3Sub(relV, vec3Scale(normal, vec3Dot(relV, normal)));
          const tangent = vec3Normalize(tangentVel);
          if (vec3LengthSq(tangent) > 0.0) {
            const fricA = first.rigidbody ? first.rigidbody.friction : 0.6;
            const fricB = second.rigidbody ? second.rigidbody.friction : 0.6;
            const friction = Math.sqrt(fricA * fricB);
            const frictionImpulse = Math.min(vec3Length(tangentVel) / totalInverse, impulse * friction);
            const frictionVec = vec3Scale(tangent, frictionImpulse);
            if (first.rigidbody && invA > 0) {
              first.rigidbody.velocity = vec3Add(first.rigidbody.velocity, vec3Scale(frictionVec, invA));
            }
            if (second.rigidbody && invB > 0) {
              second.rigidbody.velocity = vec3Sub(second.rigidbody.velocity, vec3Scale(frictionVec, invB));
            }
          }
        }
      }
    }

    this.activeContacts = Array.from(contacts).sort();
    this.lastStepContacts = contactCount;
    return contactCount;
  }

  public raycast(
    scene: SceneData,
    origin: Vec3,
    direction: Vec3,
    maxDistance = 100.0,
    options?: { includeTriggers?: boolean; ignoreObjectId?: string | null },
  ): RaycastHit | null {
    const ray = vec3Normalize(direction);
    if (vec3LengthSq(ray) <= 1e-12) return null;
    const includeTriggers = options?.includeTriggers ?? false;
    const ignoreId = options?.ignoreObjectId ?? null;

    let closest: RaycastHit | null = null;
    const axes: Vec3[] = [
      [1, 0, 0],
      [0, 1, 0],
      [0, 0, 1],
    ];

    for (const body of this.collectBodies(scene)) {
      if (body.obj.id === ignoreId) continue;
      if (body.collider.isTrigger && !includeTriggers) continue;

      let tMin = 0.0;
      let tMax = maxDistance;
      let hitNormal: Vec3 = [0, 0, 0];
      let missed = false;

      for (let i = 0; i < 3; i++) {
        const o = origin[i];
        const d = ray[i];
        const low = body.minimum[i];
        const high = body.maximum[i];
        const normalAxis = axes[i];

        if (Math.abs(d) <= 1e-12) {
          if (o < low || o > high) {
            missed = true;
            break;
          }
          continue;
        }
        let t1 = (low - o) / d;
        let t2 = (high - o) / d;
        const nearNormal: Vec3 = d > 0.0 ? vec3Scale(normalAxis, -1) : normalAxis;
        if (t1 > t2) {
          const tmp = t1;
          t1 = t2;
          t2 = tmp;
        }
        if (t1 > tMin) {
          tMin = t1;
          hitNormal = nearNormal;
        }
        tMax = Math.min(tMax, t2);
        if (tMin > tMax) {
          missed = true;
          break;
        }
      }

      if (!missed && tMin <= tMax && tMin >= 0.0 && tMin <= maxDistance) {
        const hit: RaycastHit = {
          gameObject: body.obj,
          point: vec3Add(origin, vec3Scale(ray, tMin)),
          normal: hitNormal,
          distance: tMin,
        };
        if (!closest || hit.distance < closest.distance) {
          closest = hit;
        }
      }
    }
    return closest;
  }
}
