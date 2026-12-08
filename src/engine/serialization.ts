import {
  createDefaultMaterial,
  EngineComponent,
  GameObjectData,
  MeshDescriptor,
  Quat,
  quatFromAxisAngle,
  quatMultiply,
  quatNormalize,
  SceneData,
  Vec2,
  Vec3,
} from "./types";

const FORMAT = "horror_engine_scene";
const VERSION = 7;

function finiteNum(value: unknown, label: string): number {
  if (typeof value !== "number" || !Number.isFinite(value)) {
    throw new Error(`Le champ ${label} doit être un nombre fini.`);
  }
  return value;
}

function readVec3(value: unknown, label: string): Vec3 {
  if (!Array.isArray(value) || value.length !== 3) {
    throw new Error(`Le champ ${label} doit contenir trois nombres.`);
  }
  return [
    finiteNum(value[0], label),
    finiteNum(value[1], label),
    finiteNum(value[2], label),
  ];
}

function encodeMesh(mesh: MeshDescriptor) {
  if (mesh.kind === "custom" && mesh.custom) {
    return mesh.custom;
  }
  // Export procedural mesh metadata cleanly along with standard fields
  const size = mesh.size ?? 1.0;
  const radius = mesh.radius ?? 0.5;
  const height = mesh.height ?? 1.0;
  return {
    name: `procedural_${mesh.kind}`,
    kind: mesh.kind,
    size,
    radius,
    height,
    segments: mesh.segments ?? 24,
    rings: mesh.rings ?? 16,
    positions: [[-0.5, -0.5, -0.5], [0.5, 0.5, 0.5]],
    indices: [0, 1, 0],
    normals: [[0, 1, 0], [0, 1, 0]],
    uvs: [[0, 0], [1, 1]],
  };
}

function readMesh(raw: unknown): MeshDescriptor {
  if (!raw || typeof raw !== "object") throw new Error("Maillage JSON invalide.");
  const m = raw as Record<string, unknown>;
  if (typeof m.kind === "string" && ["cube", "sphere", "cylinder", "plane"].includes(m.kind)) {
    return {
      kind: m.kind as MeshDescriptor["kind"],
      size: typeof m.size === "number" ? m.size : undefined,
      radius: typeof m.radius === "number" ? m.radius : undefined,
      height: typeof m.height === "number" ? m.height : undefined,
      segments: typeof m.segments === "number" ? m.segments : undefined,
      rings: typeof m.rings === "number" ? m.rings : undefined,
    };
  }
  const name = typeof m.name === "string" ? m.name : "mesh";

  // Un maillage personnalisé est reconnu d'abord par sa géométrie, jamais par son nom
  // (un nom contenant « sol » ou « plan » était auparavant converti à tort en plan).
  if (Array.isArray(m.positions) && m.positions.length > 3 && Array.isArray(m.indices)) {
    const positions = (m.positions as unknown[]).map((p) => readVec3(p, "sommet"));
    const indices = (m.indices as unknown[]).map((i) => {
      if (typeof i !== "number" || !Number.isInteger(i) || i < 0 || i >= positions.length) {
        throw new Error("Indice de maillage invalide.");
      }
      return i;
    });
    return {
      kind: "custom",
      custom: {
        name,
        positions,
        indices,
        normals: Array.isArray(m.normals) ? (m.normals as unknown[]).map((n) => readVec3(n, "normale")) : [],
        uvs: Array.isArray(m.uvs) ? (m.uvs as Vec2[]) : [],
      },
    };
  }

  const lower = name.toLowerCase();
  if (lower.includes("sphere") || lower.includes("sphère")) {
    return { kind: "sphere", radius: 0.5, segments: 24, rings: 16 };
  }
  if (lower.includes("cylinder") || lower.includes("cylindre")) {
    return { kind: "cylinder", radius: 0.5, height: 1.0, segments: 24 };
  }
  if (lower.includes("plane") || lower.includes("plan") || lower.includes("sol")) {
    return { kind: "plane", size: 8.0 };
  }
  return { kind: "cube", size: 1.0 };
}

function encodeObject(obj: GameObjectData): Record<string, unknown> {
  const rot = quatNormalize(obj.transform.rotation);
  const components = obj.components.map((c) => {
    switch (c.type) {
      case "MeshComponent":
        return {
          type: c.type,
          enabled: c.enabled,
          mesh: encodeMesh(c.mesh),
          material: {
            base_color: [...c.material.baseColor],
            metallic: c.material.metallic,
            roughness: c.material.roughness,
            emissive: [...c.material.emissive],
            texture_path: c.material.texturePath,
            uv_tiling: [...c.material.uvTiling],
          },
        };
      case "DirectionalLightComponent":
        return {
          type: c.type,
          enabled: c.enabled,
          direction: [...c.direction],
          color: [...c.color],
          intensity: c.intensity,
        };
      case "PointLightComponent":
        return {
          type: c.type,
          enabled: c.enabled,
          color: [...c.color],
          intensity: c.intensity,
          range: c.range,
        };
      case "AudioSourceComponent":
        return {
          type: c.type,
          enabled: c.enabled,
          sound_path: c.soundPath,
          volume: c.volume,
          loop: c.loop,
          spatial: c.spatial,
          min_distance: c.minDistance,
          max_distance: c.maxDistance,
          bus: c.bus,
          echo_amount: c.echoAmount,
          echo_delay_ms: c.echoDelayMs,
        };
      case "BoxColliderComponent":
        return {
          type: c.type,
          enabled: c.enabled,
          size: [...c.size],
          offset: [...c.offset],
          is_trigger: c.isTrigger,
        };
      case "RigidBodyComponent":
        return {
          type: c.type,
          enabled: c.enabled,
          mass: c.mass,
          use_gravity: c.useGravity,
          is_kinematic: c.isKinematic,
          restitution: c.restitution,
          friction: c.friction,
          linear_damping: c.linearDamping,
          velocity: [...c.velocity],
        };
      case "PlayerControllerComponent":
        return {
          type: c.type,
          enabled: c.enabled,
          walk_speed: c.walkSpeed,
          sprint_multiplier: c.sprintMultiplier,
          jump_speed: c.jumpSpeed,
          eye_height: c.eyeHeight,
          mouse_sensitivity: c.mouseSensitivity,
          field_of_view: c.fieldOfView,
          interaction_distance: c.interactionDistance,
        };
      case "HealthComponent":
        return {
          type: c.type,
          enabled: c.enabled,
          maximum: c.maximum,
          current: c.current,
        };
      case "MonsterAIComponent":
        return {
          type: c.type,
          enabled: c.enabled,
          walk_speed: c.walkSpeed,
          chase_speed: c.chaseSpeed,
          sight_range: c.sightRange,
          field_of_view: c.fieldOfView,
          hearing_range: c.hearingRange,
          attack_range: c.attackRange,
          attack_damage: c.attackDamage,
          attack_cooldown: c.attackCooldown,
          search_duration: c.searchDuration,
          patrol_points: c.patrolPoints.map((p) => [...p]),
        };
      case "InventoryComponent":
        return {
          type: c.type,
          enabled: c.enabled,
          max_slots: c.maxSlots,
          stack_limit: c.stackLimit,
          items: { ...c.items },
        };
      case "ItemPickupComponent":
        return {
          type: c.type,
          enabled: c.enabled,
          item_id: c.itemId,
          display_name: c.displayName,
          quantity: c.quantity,
        };
      case "LockedDoorComponent":
        return {
          type: c.type,
          enabled: c.enabled,
          required_item_id: c.requiredItemId,
          consume_key: c.consumeKey,
          locked: c.locked,
          locked_message: c.lockedMessage,
          unlocked_message: c.unlockedMessage,
        };
      case "InteractableComponent":
        return {
          type: c.type,
          enabled: c.enabled,
          prompt: c.prompt,
          max_distance: c.maxDistance,
          action: c.action,
          open_angle_degrees: c.openAngleDegrees,
          is_open: c.isOpen,
        };
    }
  });

  return {
    id: obj.id,
    name: obj.name,
    active: Boolean(obj.active),
    transform: {
      position: [...obj.transform.position],
      rotation: [...rot],
      scale: [...obj.transform.scale],
    },
    components,
    children: obj.children.map(encodeObject),
    ...(obj.prefabLink
      ? {
          prefab_link: {
            prefab_guid: obj.prefabLink.prefabGuid,
            prefab_name: obj.prefabLink.prefabName,
            source_node_id: obj.prefabLink.sourceNodeId,
          },
        }
      : {}),
  };
}

function readObject(raw: unknown, version: number): GameObjectData {
  if (!raw || typeof raw !== "object") throw new Error("Objet JSON invalide.");
  const r = raw as Record<string, unknown>;
  const id = typeof r.id === "string" && r.id.trim() ? r.id : "obj-" + Math.random().toString(36).slice(2, 9);
  const name = typeof r.name === "string" && r.name.trim() ? r.name : "Objet";
  const active = typeof r.active === "boolean" ? r.active : true;
  const tRaw = (r.transform ?? {}) as Record<string, unknown>;
  const position = readVec3(tRaw.position ?? [0, 0, 0], "position");
  const scale = readVec3(tRaw.scale ?? [1, 1, 1], "échelle");
  const rotRaw = Array.isArray(tRaw.rotation) && tRaw.rotation.length === 4 ? tRaw.rotation : [0, 0, 0, 1];
  const rotation = quatNormalize([
    finiteNum(rotRaw[0], "rotation"),
    finiteNum(rotRaw[1], "rotation"),
    finiteNum(rotRaw[2], "rotation"),
    finiteNum(rotRaw[3], "rotation"),
  ] as Quat);

  const components: EngineComponent[] = [];
  const rawComponents = Array.isArray(r.components) ? r.components : [];
  for (const cItem of rawComponents) {
    if (!cItem || typeof cItem !== "object") continue;
    const c = cItem as Record<string, unknown>;
    const enabled = typeof c.enabled === "boolean" ? c.enabled : true;
    const type = c.type;
    if (type === "MeshComponent") {
      const m = (c.material ?? {}) as Record<string, unknown>;
      components.push({
        type: "MeshComponent",
        enabled,
        mesh: readMesh(c.mesh),
        material: createDefaultMaterial({
          baseColor: readVec3(m.base_color ?? [0.72, 0.76, 0.82], "base_color"),
          metallic: finiteNum(m.metallic ?? 0.0, "metallic"),
          roughness: finiteNum(m.roughness ?? 0.72, "roughness"),
          emissive: readVec3(m.emissive ?? [0, 0, 0], "emissive"),
          texturePath: typeof m.texture_path === "string" ? m.texture_path : null,
          uvTiling: Array.isArray(m.uv_tiling) && m.uv_tiling.length === 2
            ? [finiteNum(m.uv_tiling[0], "uv"), finiteNum(m.uv_tiling[1], "uv")]
            : [1, 1],
        }),
      });
    } else if (type === "DirectionalLightComponent") {
      components.push({
        type: "DirectionalLightComponent",
        enabled,
        direction: readVec3(c.direction ?? [-0.45, -0.85, -0.35], "direction"),
        color: readVec3(c.color ?? [1, 1, 1], "color"),
        intensity: finiteNum(c.intensity ?? 2.0, "intensity"),
      });
    } else if (type === "PointLightComponent") {
      components.push({
        type: "PointLightComponent",
        enabled,
        color: readVec3(c.color ?? [1, 1, 1], "color"),
        intensity: finiteNum(c.intensity ?? 8.0, "intensity"),
        range: finiteNum(c.range ?? 8.0, "range"),
      });
    } else if (type === "AudioSourceComponent" && version >= 3) {
      components.push({
        type: "AudioSourceComponent",
        enabled,
        soundPath: typeof c.sound_path === "string" ? c.sound_path : "",
        volume: finiteNum(c.volume ?? 1.0, "volume"),
        loop: Boolean(c.loop ?? false),
        spatial: Boolean(c.spatial ?? true),
        minDistance: finiteNum(c.min_distance ?? 1.0, "min_distance"),
        maxDistance: finiteNum(c.max_distance ?? 20.0, "max_distance"),
        bus: c.bus === "AMBIANCE" ? "AMBIANCE" : "SFX",
        echoAmount: finiteNum(c.echo_amount ?? 0.0, "echo_amount"),
        echoDelayMs: Math.round(finiteNum(c.echo_delay_ms ?? 180, "echo_delay_ms")),
      });
    } else if (type === "BoxColliderComponent" && version >= 4) {
      components.push({
        type: "BoxColliderComponent",
        enabled,
        size: readVec3(c.size ?? [1, 1, 1], "size"),
        offset: readVec3(c.offset ?? [0, 0, 0], "offset"),
        isTrigger: Boolean(c.is_trigger ?? false),
      });
    } else if (type === "RigidBodyComponent" && version >= 4) {
      components.push({
        type: "RigidBodyComponent",
        enabled,
        mass: finiteNum(c.mass ?? 1.0, "mass"),
        useGravity: Boolean(c.use_gravity ?? true),
        isKinematic: Boolean(c.is_kinematic ?? false),
        restitution: finiteNum(c.restitution ?? 0.05, "restitution"),
        friction: finiteNum(c.friction ?? 0.6, "friction"),
        linearDamping: finiteNum(c.linear_damping ?? 0.02, "linear_damping"),
        velocity: readVec3(c.velocity ?? [0, 0, 0], "velocity"),
      });
    } else if (type === "PlayerControllerComponent" && version >= 5) {
      components.push({
        type: "PlayerControllerComponent",
        enabled,
        walkSpeed: finiteNum(c.walk_speed ?? 4.5, "walk_speed"),
        sprintMultiplier: finiteNum(c.sprint_multiplier ?? 1.65, "sprint_multiplier"),
        jumpSpeed: finiteNum(c.jump_speed ?? 5.0, "jump_speed"),
        eyeHeight: finiteNum(c.eye_height ?? 0.68, "eye_height"),
        mouseSensitivity: finiteNum(c.mouse_sensitivity ?? 0.0025, "mouse_sensitivity"),
        fieldOfView: finiteNum(c.field_of_view ?? 75.0, "field_of_view"),
        interactionDistance: finiteNum(c.interaction_distance ?? 2.8, "interaction_distance"),
      });
    } else if (type === "HealthComponent" && version >= 6) {
      components.push({
        type: "HealthComponent",
        enabled,
        maximum: finiteNum(c.maximum ?? 100, "maximum"),
        current: finiteNum(c.current ?? 100, "current"),
      });
    } else if (type === "MonsterAIComponent" && version >= 6) {
      const patrol = Array.isArray(c.patrol_points)
        ? (c.patrol_points as unknown[]).map((p) => readVec3(p, "patrol_point"))
        : [];
      components.push({
        type: "MonsterAIComponent",
        enabled,
        walkSpeed: finiteNum(c.walk_speed ?? 2.0, "walk_speed"),
        chaseSpeed: finiteNum(c.chase_speed ?? 4.0, "chase_speed"),
        sightRange: finiteNum(c.sight_range ?? 14.0, "sight_range"),
        fieldOfView: finiteNum(c.field_of_view ?? 105.0, "field_of_view"),
        hearingRange: finiteNum(c.hearing_range ?? 10.0, "hearing_range"),
        attackRange: finiteNum(c.attack_range ?? 1.6, "attack_range"),
        attackDamage: finiteNum(c.attack_damage ?? 15.0, "attack_damage"),
        attackCooldown: finiteNum(c.attack_cooldown ?? 1.2, "attack_cooldown"),
        searchDuration: finiteNum(c.search_duration ?? 5.0, "search_duration"),
        patrolPoints: patrol,
        state: "patrol",
        lastKnownPosition: null,
        stateTimer: 0,
        attackTimer: 0,
        patrolIndex: 0,
        lastDamage: 0,
      });
    } else if (type === "InventoryComponent" && version >= 7) {
      components.push({
        type: "InventoryComponent",
        enabled,
        maxSlots: Math.max(1, Math.round(finiteNum(c.max_slots ?? 12, "max_slots"))),
        stackLimit: Math.max(1, Math.round(finiteNum(c.stack_limit ?? 99, "stack_limit"))),
        items: (c.items && typeof c.items === "object" ? { ...(c.items as Record<string, number>) } : {}),
      });
    } else if (type === "ItemPickupComponent" && version >= 7) {
      components.push({
        type: "ItemPickupComponent",
        enabled,
        itemId: typeof c.item_id === "string" ? c.item_id : "item",
        displayName: typeof c.display_name === "string" ? c.display_name : "Objet",
        quantity: Math.max(1, Math.round(finiteNum(c.quantity ?? 1, "quantity"))),
      });
    } else if (type === "LockedDoorComponent" && version >= 7) {
      components.push({
        type: "LockedDoorComponent",
        enabled,
        requiredItemId: typeof c.required_item_id === "string" ? c.required_item_id : "cle_laboratoire",
        consumeKey: Boolean(c.consume_key ?? false),
        locked: Boolean(c.locked ?? true),
        lockedMessage: typeof c.locked_message === "string" ? c.locked_message : "La porte est verrouillée.",
        unlockedMessage: typeof c.unlocked_message === "string" ? c.unlocked_message : "La serrure s'ouvre.",
      });
    } else if (type === "InteractableComponent" && version >= 5) {
      const openAngleDegrees = finiteNum(c.open_angle_degrees ?? 90.0, "open_angle_degrees");
      const isOpen = Boolean(c.is_open ?? false);
      // La rotation sauvegardée d'une porte ouverte est déjà la rotation « ouverte » :
      // on retrouve la rotation fermée en retirant l'angle d'ouverture, sinon la porte
      // se refermait dans le mauvais sens après un rechargement.
      const closedRotation: Quat = isOpen
        ? quatNormalize(
            quatMultiply(rotation, quatFromAxisAngle([0, 1, 0], (-openAngleDegrees * Math.PI) / 180.0)),
          )
        : [rotation[0], rotation[1], rotation[2], rotation[3]];
      components.push({
        type: "InteractableComponent",
        enabled,
        prompt: typeof c.prompt === "string" ? c.prompt : "Interagir",
        maxDistance: finiteNum(c.max_distance ?? 2.8, "max_distance"),
        action: c.action === "toggle_active" ? "toggle_active" : "toggle_door",
        openAngleDegrees,
        isOpen,
        closedRotation,
      });
    } else {
      throw new Error(`Type de composant non pris en charge : ${String(type)}`);
    }
  }

  const prefabRaw = r.prefab_link as Record<string, unknown> | undefined;
  const prefabLink =
    prefabRaw && typeof prefabRaw === "object" && typeof prefabRaw.prefab_guid === "string"
      ? {
          prefabGuid: prefabRaw.prefab_guid,
          prefabName: typeof prefabRaw.prefab_name === "string" ? prefabRaw.prefab_name : "Prefab",
          sourceNodeId: typeof prefabRaw.source_node_id === "string" ? prefabRaw.source_node_id : id,
        }
      : undefined;

  const childrenRaw = Array.isArray(r.children) ? r.children : [];
  return {
    id,
    name,
    active,
    transform: { position, rotation, scale },
    components,
    children: childrenRaw.map((child) => readObject(child, version)),
    ...(prefabLink ? { prefabLink } : {}),
  };
}

export const SceneSerializer = {
  toJSON(scene: SceneData): string {
    const payload = {
      format: FORMAT,
      version: VERSION,
      scene: {
        id: scene.id,
        name: scene.name,
        objects: scene.objects.map(encodeObject),
      },
    };
    return JSON.stringify(payload, null, 2);
  },

  fromJSON(jsonText: string): SceneData {
    const root = JSON.parse(jsonText) as Record<string, unknown>;
    if (!root || root.format !== FORMAT) {
      throw new Error("Ce fichier n'est pas un fichier de scène HORROR ENGINE.");
    }
    const version = root.version;
    if (typeof version !== "number" || ![1, 2, 3, 4, 5, 6, 7].includes(version)) {
      throw new Error(`Version de scène non prise en charge : ${String(version)}`);
    }
    const sceneData = root.scene as Record<string, unknown>;
    if (!sceneData || typeof sceneData.name !== "string" || !Array.isArray(sceneData.objects)) {
      throw new Error("Structure de scène JSON invalide.");
    }
    return {
      id: typeof sceneData.id === "string" ? sceneData.id : "scene-imported",
      name: sceneData.name,
      objects: sceneData.objects.map((o) => readObject(o, version)),
    };
  },
};
