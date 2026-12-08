import { PhysicsSystem } from "./physics";
import {
  GameObjectData,
  getComponent,
  getWorldTransform,
  InteractableComponentData,
  InventoryComponentData,
  isHierarchyActive,
  iterSceneObjects,
  LockedDoorComponentData,
  MonsterAIComponentData,
  MonsterAIState,
  PlayerControllerComponentData,
  quatFromAxisAngle,
  quatMultiply,
  quatNormalize,
  rotateVec3ByQuat,
  SceneData,
  Vec3,
  vec3Add,
  vec3Dot,
  vec3Length,
  vec3LengthSq,
  vec3Normalize,
  vec3Scale,
  vec3Sub,
} from "./types";

// --- Inventory Helpers ---
export function getInventoryUsedSlots(inv: InventoryComponentData): number {
  let slots = 0;
  for (const amount of Object.values(inv.items)) {
    slots += Math.ceil(amount / inv.stackLimit);
  }
  return slots;
}

export function addInventoryItem(inv: InventoryComponentData, itemId: string, quantity = 1): number {
  const key = itemId.trim();
  if (!key || quantity <= 0) return 0;
  const current = inv.items[key] ?? 0;
  const freeSlots = Math.max(0, inv.maxSlots - getInventoryUsedSlots(inv));
  const remainder = current % inv.stackLimit;
  const roomInLastStack = current > 0 && remainder > 0 ? inv.stackLimit - remainder : 0;
  const capacity = roomInLastStack + freeSlots * inv.stackLimit;
  const added = Math.min(quantity, capacity);
  if (added > 0) {
    inv.items[key] = current + added;
  }
  return added;
}

export function hasInventoryItem(inv: InventoryComponentData, itemId: string, quantity = 1): boolean {
  return (inv.items[itemId.trim()] ?? 0) >= quantity;
}

export function removeInventoryItem(inv: InventoryComponentData, itemId: string, quantity = 1): boolean {
  const key = itemId.trim();
  const current = inv.items[key] ?? 0;
  if (current < quantity) return false;
  if (current === quantity) {
    delete inv.items[key];
  } else {
    inv.items[key] = current - quantity;
  }
  return true;
}

export function interactWithObject(
  obj: GameObjectData,
  interactable: InteractableComponentData,
  lockedDoor?: LockedDoorComponentData,
  inventory?: InventoryComponentData | null,
): { message: string; unlocked?: boolean; toggledDoor?: boolean } {
  if (lockedDoor && lockedDoor.enabled && lockedDoor.locked) {
    if (!inventory || !hasInventoryItem(inventory, lockedDoor.requiredItemId)) {
      return { message: lockedDoor.lockedMessage };
    }
    if (lockedDoor.consumeKey && !removeInventoryItem(inventory, lockedDoor.requiredItemId)) {
      return { message: lockedDoor.lockedMessage };
    }
    lockedDoor.locked = false;
    return { message: lockedDoor.unlockedMessage, unlocked: true };
  }

  if (interactable.action === "toggle_active") {
    obj.active = !obj.active;
    return { message: obj.active ? "Objet activé" : "Objet désactivé" };
  }

  // toggle_door
  interactable.isOpen = !interactable.isOpen;
  if (!interactable.closedRotation) {
    interactable.closedRotation = [...obj.transform.rotation];
  }
  const base = interactable.closedRotation;
  const angleRad = ((interactable.openAngleDegrees * Math.PI) / 180.0) * (interactable.isOpen ? 1.0 : 0.0);
  obj.transform.rotation = quatNormalize(quatMultiply(base, quatFromAxisAngle([0, 1, 0], angleRad)));
  return { message: interactable.isOpen ? "Porte ouverte" : "Porte fermée", toggledDoor: true };
}

// --- Monster AI System ---
interface NoiseEvent {
  position: Vec3;
  loudness: number;
  ttl: number;
}

export class MonsterAISystem {
  public enabled = true;
  private noises: NoiseEvent[] = [];
  public monstersUpdated = 0;

  public reportNoise(position: Vec3, loudness = 1.0): void {
    if (loudness <= 0) return;
    this.noises.push({ position: [...position], loudness: Math.min(1, loudness), ttl: 2.0 });
    if (this.noises.length > 128) this.noises.shift();
  }

  private findPlayer(scene: SceneData): GameObjectData | null {
    for (const obj of iterSceneObjects(scene)) {
      if (isHierarchyActive(scene, obj.id)) {
        const pc = getComponent(obj, "PlayerControllerComponent");
        if (pc && pc.enabled) return obj;
      }
    }
    return null;
  }

  private isVisible(
    scene: SceneData,
    physics: PhysicsSystem,
    monster: GameObjectData,
    player: GameObjectData,
    ai: MonsterAIComponentData,
  ): boolean {
    const mWorld = getWorldTransform(scene, monster.id);
    const pWorld = getWorldTransform(scene, player.id);
    if (!mWorld || !pWorld) return false;
    const offset = vec3Sub(pWorld.position, mWorld.position);
    const distance = vec3Length(offset);
    if (distance > ai.sightRange || distance <= 1e-6) return false;
    const dir = vec3Normalize(offset);
    const forward = vec3Normalize(rotateVec3ByQuat([0, 0, -1], monster.transform.rotation));
    const cosThreshold = Math.cos(((ai.fieldOfView * 0.5) * Math.PI) / 180.0);
    if (vec3Dot(forward, dir) < cosThreshold) return false;

    const rayOrigin: Vec3 = [mWorld.position[0], mWorld.position[1] + 0.8, mWorld.position[2]];
    const hit = physics.raycast(scene, rayOrigin, dir, Math.max(0, distance - 0.25), {
      ignoreObjectId: monster.id,
    });
    return hit === null || hit.gameObject.id === player.id;
  }

  private heardNoise(scene: SceneData, monster: GameObjectData, ai: MonsterAIComponentData): Vec3 | null {
    const mWorld = getWorldTransform(scene, monster.id);
    if (!mWorld) return null;
    let best: Vec3 | null = null;
    let bestScore = 0;
    for (const noise of this.noises) {
      const reach = ai.hearingRange * noise.loudness;
      const distance = vec3Length(vec3Sub(noise.position, mWorld.position));
      const score = reach > 0 && distance <= reach ? noise.loudness * (1 - distance / reach) : 0;
      if (score > bestScore) {
        best = noise.position;
        bestScore = score;
      }
    }
    return best;
  }

  private moveTowards(monster: GameObjectData, target: Vec3, speed: number, dt: number): boolean {
    const delta = vec3Sub(target, monster.transform.position);
    const flat: Vec3 = [delta[0], 0, delta[2]];
    const distance = vec3Length(flat);
    const rb = getComponent(monster, "RigidBodyComponent");
    if (distance <= 0.18) {
      if (rb) rb.velocity = [0, rb.velocity[1], 0];
      return true;
    }
    const dir = vec3Scale(flat, 1 / distance);
    if (rb && rb.enabled) {
      rb.velocity = [dir[0] * speed, rb.velocity[1], dir[2] * speed];
    } else {
      const step = Math.min(distance, speed * dt);
      monster.transform.position = vec3Add(monster.transform.position, vec3Scale(dir, step));
    }
    // Une rotation de yaw autour de +Y oriente l'avant (0,0,-1) vers (-sin, 0, -cos) :
    // il faut donc inverser le signe de X pour que le monstre regarde vraiment vers dir.
    const yaw = Math.atan2(-dir[0], -dir[2]);
    monster.transform.rotation = quatFromAxisAngle([0, 1, 0], yaw);
    return false;
  }

  private setState(ai: MonsterAIComponentData, name: MonsterAIState): void {
    if (ai.state !== name) {
      ai.state = name;
      ai.stateTimer = 0.0;
    }
  }

  public update(
    scene: SceneData,
    physics: PhysicsSystem,
    deltaTime: number,
    onAttack?: (damage: number, monster: GameObjectData) => void,
  ): void {
    if (!this.enabled || deltaTime <= 0) return;
    const dt = Math.min(deltaTime, 0.1);
    this.noises = this.noises
      .map((n) => ({ ...n, ttl: n.ttl - dt }))
      .filter((n) => n.ttl > 0);

    const player = this.findPlayer(scene);
    const playerHealth = player ? getComponent(player, "HealthComponent") : undefined;
    this.monstersUpdated = 0;
    if (!player) return;
    const pWorld = getWorldTransform(scene, player.id);
    if (!pWorld) return;

    for (const monster of iterSceneObjects(scene)) {
      if (!isHierarchyActive(scene, monster.id)) continue;
      const ai = getComponent(monster, "MonsterAIComponent");
      if (!ai || !ai.enabled) continue;
      const mHealth = getComponent(monster, "HealthComponent");
      if (mHealth && mHealth.current <= 0) continue;

      this.monstersUpdated++;
      ai.attackTimer = Math.max(0, ai.attackTimer - dt);
      ai.stateTimer += dt;

      const visible = this.isVisible(scene, physics, monster, player, ai);
      if (visible) {
        ai.lastKnownPosition = [...pWorld.position];
        this.setState(ai, "chase");
      } else {
        const heard = this.heardNoise(scene, monster, ai);
        if (heard && ai.state !== "chase" && ai.state !== "attack") {
          ai.lastKnownPosition = [...heard];
          this.setState(ai, "suspicion");
        }
      }

      const mWorld = getWorldTransform(scene, monster.id);
      const distance = mWorld ? vec3Length(vec3Sub(pWorld.position, mWorld.position)) : 999;

      if (ai.state === "attack" && !visible) {
        this.setState(ai, "search");
      }

      if (visible && distance <= ai.attackRange) {
        this.setState(ai, "attack");
        const rb = getComponent(monster, "RigidBodyComponent");
        if (rb) rb.velocity = [0, rb.velocity[1], 0];
        if (ai.attackTimer <= 0) {
          if (playerHealth) {
            const before = playerHealth.current;
            playerHealth.current = Math.max(0, playerHealth.current - ai.attackDamage);
            ai.lastDamage = before - playerHealth.current;
            if (ai.lastDamage > 0 && onAttack) {
              onAttack(ai.lastDamage, monster);
            }
          }
          ai.attackTimer = ai.attackCooldown;
        }
        continue;
      }

      if (ai.state === "chase") {
        if (ai.lastKnownPosition) {
          this.moveTowards(monster, ai.lastKnownPosition, ai.chaseSpeed, dt);
        }
        if (!visible) {
          this.setState(ai, "search");
        }
      } else if (ai.state === "suspicion") {
        if (ai.lastKnownPosition) {
          this.moveTowards(monster, ai.lastKnownPosition, ai.walkSpeed, dt);
        }
        if (ai.stateTimer >= 0.6) {
          this.setState(ai, "search");
        }
      } else if (ai.state === "search") {
        const arrived = !ai.lastKnownPosition || this.moveTowards(monster, ai.lastKnownPosition, ai.walkSpeed, dt);
        if (arrived || ai.stateTimer >= ai.searchDuration) {
          ai.lastKnownPosition = null;
          this.setState(ai, "patrol");
        }
      } else if (ai.state === "patrol") {
        if (ai.patrolPoints.length > 0) {
          const target = ai.patrolPoints[ai.patrolIndex % ai.patrolPoints.length];
          if (this.moveTowards(monster, target, ai.walkSpeed, dt)) {
            ai.patrolIndex = (ai.patrolIndex + 1) % ai.patrolPoints.length;
          }
        } else {
          const rb = getComponent(monster, "RigidBodyComponent");
          if (rb) rb.velocity = [0, rb.velocity[1], 0];
        }
      }
    }
  }
}

// --- FPS Camera & Player Runtime ---
export interface FPSHudSnapshot {
  prompt: string;
  lastInteraction: string;
  healthCurrent: number;
  healthMax: number;
  inventoryItems: Array<[string, number]>;
  monsterState: MonsterAIState | null;
  isDead: boolean;
}

export class PlayerFPSRuntime {
  public yaw = 0;
  public pitch = 0;
  public cameraPosition: Vec3 = [0, 1, 5];
  public lastPrompt = "";
  public lastInteraction = "";
  private noiseTimer = 0;
  private jumpRequested = false;

  public resetFromPlayer(player: GameObjectData, controller: PlayerControllerComponentData): void {
    const forward = rotateVec3ByQuat([0, 0, -1], player.transform.rotation);
    this.yaw = Math.atan2(forward[0], -forward[2]);
    this.pitch = 0;
    this.cameraPosition = [
      player.transform.position[0],
      player.transform.position[1] + controller.eyeHeight,
      player.transform.position[2],
    ];
    this.lastPrompt = "";
    this.lastInteraction = "Mode jeu actif — Échap pour revenir à l'éditeur.";
    this.noiseTimer = 0;
    this.jumpRequested = false;
  }

  public requestJump(): void {
    this.jumpRequested = true;
  }

  public rotate(deltaX: number, deltaY: number, sensitivity: number): void {
    this.yaw -= deltaX * sensitivity;
    const limit = (89 * Math.PI) / 180;
    this.pitch = Math.max(-limit, Math.min(limit, this.pitch - deltaY * sensitivity));
  }

  public getForward(): Vec3 {
    const cosPitch = Math.cos(this.pitch);
    return vec3Normalize([
      Math.sin(this.yaw) * cosPitch,
      Math.sin(this.pitch),
      -Math.cos(this.yaw) * cosPitch,
    ]);
  }

  public getRight(): Vec3 {
    return vec3Normalize([Math.cos(this.yaw), 0, Math.sin(this.yaw)]);
  }

  public interact(
    scene: SceneData,
    physics: PhysicsSystem,
    player: GameObjectData,
    controller: PlayerControllerComponentData,
  ): { sound: "pickup" | "door" | "locked" | "none" } {
    const hit = physics.raycast(scene, this.cameraPosition, this.getForward(), controller.interactionDistance, {
      includeTriggers: true,
      ignoreObjectId: player.id,
    });
    if (!hit) {
      this.lastInteraction = "Rien à portée.";
      return { sound: "none" };
    }
    const target = hit.gameObject;
    const pickup = getComponent(target, "ItemPickupComponent");
    const inventory = getComponent(player, "InventoryComponent") ?? null;

    if (pickup && pickup.enabled) {
      if (!inventory) {
        this.lastInteraction = "Le joueur ne possède pas d'inventaire.";
        return { sound: "none" };
      }
      const added = addInventoryItem(inventory, pickup.itemId, pickup.quantity);
      if (added <= 0) {
        this.lastInteraction = "Inventaire plein.";
        return { sound: "locked" };
      }
      pickup.quantity -= added;
      this.lastInteraction = `Récupéré : ${pickup.displayName} x${added}`;
      if (pickup.quantity <= 0) {
        target.active = false;
      }
      return { sound: "pickup" };
    }

    const interactable = getComponent(target, "InteractableComponent");
    if (!interactable || !interactable.enabled || hit.distance > interactable.maxDistance) {
      this.lastInteraction = "Cet objet n'est pas interactif.";
      return { sound: "none" };
    }

    const locked = getComponent(target, "LockedDoorComponent");
    const result = interactWithObject(target, interactable, locked, inventory);
    this.lastInteraction = result.message;
    if (locked && locked.locked) return { sound: "locked" };
    return { sound: "door" };
  }

  public update(
    scene: SceneData,
    physics: PhysicsSystem,
    aiSystem: MonsterAISystem,
    keys: Set<string>,
    deltaTime: number,
  ): { stepSound: boolean } {
    const player = iterSceneObjects(scene).find(
      (o) => isHierarchyActive(scene, o.id) && getComponent(o, "PlayerControllerComponent")?.enabled,
    );
    if (!player) return { stepSound: false };
    const controller = getComponent(player, "PlayerControllerComponent");
    const rb = getComponent(player, "RigidBodyComponent");
    if (!controller || !rb || !rb.enabled) return { stepSound: false };

    const health = getComponent(player, "HealthComponent");
    if (health && health.current <= 0) {
      rb.velocity = [0, rb.velocity[1], 0];
      return { stepSound: false };
    }

    const forward = this.getForward();
    const flatForward = vec3Normalize([forward[0], 0, forward[2]]);
    const right = this.getRight();

    const forwardInput =
      (keys.has("KeyW") || keys.has("KeyZ") || keys.has("ArrowUp") ? 1 : 0) -
      (keys.has("KeyS") || keys.has("ArrowDown") ? 1 : 0);
    const rightInput =
      (keys.has("KeyD") || keys.has("ArrowRight") ? 1 : 0) -
      (keys.has("KeyA") || keys.has("KeyQ") || keys.has("ArrowLeft") ? 1 : 0);

    let dir = vec3Add(vec3Scale(flatForward, forwardInput), vec3Scale(right, rightInput));
    if (vec3LengthSq(dir) > 1.0) dir = vec3Normalize(dir);

    const sprinting = keys.has("ShiftLeft") || keys.has("ShiftRight");
    const speed = controller.walkSpeed * (sprinting ? controller.sprintMultiplier : 1.0);

    const pWorld = getWorldTransform(scene, player.id)?.position ?? player.transform.position;
    const groundOrigin: Vec3 = [pWorld[0], pWorld[1] - 0.82, pWorld[2]];
    const groundHit = physics.raycast(scene, groundOrigin, [0, -1, 0], 0.22, { ignoreObjectId: player.id });
    const grounded = groundHit !== null && groundHit.normal[1] > 0.35;

    let vertical = rb.velocity[1];
    if (grounded && vertical < 0) vertical = 0;
    if (this.jumpRequested && grounded && controller.jumpSpeed > 0) {
      vertical = controller.jumpSpeed;
    }
    this.jumpRequested = false;

    rb.velocity = [dir[0] * speed, vertical, dir[2] * speed];

    let stepSound = false;
    this.noiseTimer -= deltaTime;
    if (vec3LengthSq(dir) > 0.01 && this.noiseTimer <= 0) {
      aiSystem.reportNoise(pWorld, sprinting ? 0.85 : 0.45);
      this.noiseTimer = sprinting ? 0.35 : 0.65;
      if (grounded) stepSound = true;
    }

    const updatedWorld = getWorldTransform(scene, player.id)?.position ?? player.transform.position;
    this.cameraPosition = [updatedWorld[0], updatedWorld[1] + controller.eyeHeight, updatedWorld[2]];

    const hit = physics.raycast(scene, this.cameraPosition, this.getForward(), controller.interactionDistance, {
      includeTriggers: true,
      ignoreObjectId: player.id,
    });
    const target = hit?.gameObject ?? null;
    const pickup = target ? getComponent(target, "ItemPickupComponent") : undefined;
    const interactable = target ? getComponent(target, "InteractableComponent") : undefined;
    const locked = target ? getComponent(target, "LockedDoorComponent") : undefined;

    if (pickup && pickup.enabled) {
      this.lastPrompt = `Ramasser ${pickup.displayName} x${pickup.quantity}`;
    } else if (interactable && interactable.enabled && hit && hit.distance <= interactable.maxDistance) {
      this.lastPrompt =
        interactable.prompt + (locked && locked.enabled && locked.locked ? " (verrouillée)" : "");
    } else {
      this.lastPrompt = "";
    }

    return { stepSound };
  }
}
