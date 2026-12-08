import {
  createDefaultMaterial,
  GameObjectData,
  generateId,
  MeshDescriptor,
  ObjectKind,
  Quat,
  quatFromAxisAngle,
  SceneData,
  Vec3,
} from "./types";

function makeObject(
  name: string,
  position: Vec3 = [0, 0, 0],
  rotation: Quat = [0, 0, 0, 1],
  scale: Vec3 = [1, 1, 1],
): GameObjectData {
  return {
    id: generateId(),
    name,
    active: true,
    transform: {
      position: [...position],
      rotation: [...rotation],
      scale: [...scale],
    },
    components: [],
    children: [],
  };
}

function addPart(
  parent: GameObjectData,
  name: string,
  mesh: MeshDescriptor,
  position: Vec3 = [0, 0, 0],
  scale: Vec3 = [1, 1, 1],
  rotation: Quat = [0, 0, 0, 1],
  materialOverrides?: Parameters<typeof createDefaultMaterial>[0],
): GameObjectData {
  const child = makeObject(name, position, rotation, scale);
  child.components.push({
    type: "MeshComponent",
    enabled: true,
    mesh,
    material: createDefaultMaterial(materialOverrides),
  });
  parent.children.push(child);
  return child;
}

export function createEditorObject(kind: ObjectKind, index = 1): GameObjectData {
  const row = Math.floor(index / 4);
  const col = index % 4;
  const spawn: Vec3 = [col * 1.8, 0.0, row * 1.8];
  let obj: GameObjectData;

  switch (kind) {
    case "empty":
      obj = makeObject("Objet vide");
      break;
    case "cube":
      obj = makeObject("Cube");
      obj.components.push({
        type: "MeshComponent",
        enabled: true,
        mesh: { kind: "cube", size: 1.0 },
        material: createDefaultMaterial(),
      });
      break;
    case "sphere":
      obj = makeObject("Sphère");
      obj.components.push({
        type: "MeshComponent",
        enabled: true,
        mesh: { kind: "sphere", radius: 0.5, segments: 24, rings: 16 },
        material: createDefaultMaterial(),
      });
      break;
    case "cylinder":
      obj = makeObject("Cylindre");
      obj.components.push({
        type: "MeshComponent",
        enabled: true,
        mesh: { kind: "cylinder", radius: 0.5, height: 1.0, segments: 24 },
        material: createDefaultMaterial(),
      });
      break;
    case "floor":
      obj = makeObject("Sol");
      obj.components.push({
        type: "MeshComponent",
        enabled: true,
        mesh: { kind: "plane", size: 8.0 },
        material: createDefaultMaterial({ baseColor: [0.28, 0.3, 0.34], roughness: 0.88 }),
      });
      obj.components.push({
        type: "BoxColliderComponent",
        enabled: true,
        size: [8.0, 0.2, 8.0],
        offset: [0, -0.1, 0],
        isTrigger: false,
      });
      break;
    case "wall":
      obj = makeObject("Mur", [0.0, 1.5, 0.0], [0, 0, 0, 1], [4.0, 3.0, 0.2]);
      obj.components.push({
        type: "MeshComponent",
        enabled: true,
        mesh: { kind: "cube", size: 1.0 },
        material: createDefaultMaterial({ baseColor: [0.42, 0.44, 0.48], roughness: 0.85 }),
      });
      obj.components.push({
        type: "BoxColliderComponent",
        enabled: true,
        size: [1.0, 1.0, 1.0],
        offset: [0, 0, 0],
        isTrigger: false,
      });
      break;
    case "door":
      obj = makeObject("Porte");
      addPart(obj, "Montant gauche", { kind: "cube", size: 1 }, [-0.55, 1.1, 0], [0.12, 2.2, 0.16], [0, 0, 0, 1], { baseColor: [0.28, 0.2, 0.15], roughness: 0.8 });
      addPart(obj, "Montant droit", { kind: "cube", size: 1 }, [0.55, 1.1, 0], [0.12, 2.2, 0.16], [0, 0, 0, 1], { baseColor: [0.28, 0.2, 0.15], roughness: 0.8 });
      addPart(obj, "Traverse supérieure", { kind: "cube", size: 1 }, [0, 2.14, 0], [1.22, 0.12, 0.16], [0, 0, 0, 1], { baseColor: [0.28, 0.2, 0.15], roughness: 0.8 });
      addPart(obj, "Panneau de porte", { kind: "cube", size: 1 }, [0, 1.02, 0.035], [0.96, 1.98, 0.08], [0, 0, 0, 1], { baseColor: [0.42, 0.28, 0.2], roughness: 0.72 });
      addPart(obj, "Poignée", { kind: "sphere", radius: 0.5 }, [0.38, 1.05, 0.11], [0.07, 0.07, 0.07], [0, 0, 0, 1], { baseColor: [0.85, 0.72, 0.3], metallic: 0.9, roughness: 0.25 });
      break;
    case "light":
      obj = makeObject("Lumière ponctuelle");
      obj.components.push({
        type: "PointLightComponent",
        enabled: true,
        color: [1.0, 0.88, 0.72],
        intensity: 12.0,
        range: 12.0,
      });
      addPart(obj, "Support", { kind: "cylinder", radius: 0.07, height: 0.45 }, [0, 1.55, 0], [1, 1, 1], [0, 0, 0, 1], { baseColor: [0.25, 0.25, 0.28], metallic: 0.8, roughness: 0.35 });
      addPart(obj, "Ampoule", { kind: "sphere", radius: 0.24 }, [0, 1.92, 0], [1, 1, 1], [0, 0, 0, 1], { baseColor: [1.0, 0.92, 0.75], emissive: [1.0, 0.85, 0.55], roughness: 0.2 });
      for (let axis = 0; axis < 3; axis++) {
        const angle = (axis * Math.PI * 2) / 3;
        const dx = Math.cos(angle);
        const dz = Math.sin(angle);
        addPart(
          obj,
          `Rayon ${axis + 1}`,
          { kind: "cube", size: 1 },
          [dx * 0.38, 1.92, dz * 0.38],
          [0.045, 0.045, 0.22],
          quatFromAxisAngle([0, 1, 0], -angle),
          { emissive: [0.6, 0.5, 0.3], baseColor: [1, 0.9, 0.7] },
        );
      }
      break;
    case "directional_light":
      obj = makeObject("Lumière directionnelle");
      obj.components.push({
        type: "DirectionalLightComponent",
        enabled: true,
        direction: [-0.45, -0.85, -0.35],
        color: [0.85, 0.9, 1.0],
        intensity: 2.0,
      });
      addPart(obj, "Repère lumineux", { kind: "sphere", radius: 0.18 }, [0, 0, 0], [1, 1, 1], [0, 0, 0, 1], {
        emissive: [0.25, 0.28, 0.4],
      });
      break;
    case "camera":
      obj = makeObject("Caméra (repère visuel)");
      addPart(obj, "Boîtier", { kind: "cube", size: 1 }, [0, 0, 0], [0.65, 0.42, 0.38], [0, 0, 0, 1], { baseColor: [0.18, 0.2, 0.24], metallic: 0.5, roughness: 0.45 });
      addPart(obj, "Objectif", { kind: "cylinder", radius: 0.13, height: 0.28 }, [0, 0, 0.29], [1, 1, 1], quatFromAxisAngle([1, 0, 0], Math.PI / 2), { baseColor: [0.1, 0.12, 0.16], metallic: 0.85, roughness: 0.2 });
      addPart(obj, "Viseur", { kind: "cube", size: 1 }, [0, 0.27, -0.02], [0.24, 0.12, 0.2], [0, 0, 0, 1], { baseColor: [0.25, 0.28, 0.32], roughness: 0.5 });
      break;
    case "monster":
      obj = makeObject("Monstre (prototype)");
      addPart(obj, "Torse", { kind: "cube", size: 1 }, [0, 1.15, 0], [0.62, 1.0, 0.34], [0, 0, 0, 1], { baseColor: [0.28, 0.07, 0.07], roughness: 0.85 });
      addPart(obj, "Tête", { kind: "sphere", radius: 0.34 }, [0, 1.92, 0], [1, 1, 1], [0, 0, 0, 1], { baseColor: [0.34, 0.09, 0.08], roughness: 0.8 });
      addPart(obj, "Œil gauche", { kind: "sphere", radius: 0.055 }, [-0.13, 1.98, 0.29], [1, 1, 1], [0, 0, 0, 1], { baseColor: [1.0, 0.15, 0.1], emissive: [1.8, 0.2, 0.1], roughness: 0.15 });
      addPart(obj, "Œil droit", { kind: "sphere", radius: 0.055 }, [0.13, 1.98, 0.29], [1, 1, 1], [0, 0, 0, 1], { baseColor: [1.0, 0.15, 0.1], emissive: [1.8, 0.2, 0.1], roughness: 0.15 });
      addPart(obj, "Bras gauche", { kind: "cylinder", radius: 0.11, height: 0.9 }, [-0.43, 1.2, 0], [1, 1, 1], quatFromAxisAngle([0, 0, -1], -0.22), { baseColor: [0.26, 0.06, 0.06], roughness: 0.88 });
      addPart(obj, "Bras droit", { kind: "cylinder", radius: 0.11, height: 0.9 }, [0.43, 1.2, 0], [1, 1, 1], quatFromAxisAngle([0, 0, -1], 0.22), { baseColor: [0.26, 0.06, 0.06], roughness: 0.88 });
      addPart(obj, "Jambe gauche", { kind: "cube", size: 1 }, [-0.18, 0.35, 0], [0.2, 0.7, 0.24], [0, 0, 0, 1], { baseColor: [0.2, 0.05, 0.05], roughness: 0.9 });
      addPart(obj, "Jambe droite", { kind: "cube", size: 1 }, [0.18, 0.35, 0], [0.2, 0.7, 0.24], [0, 0, 0, 1], { baseColor: [0.2, 0.05, 0.05], roughness: 0.9 });
      break;
  }

  obj.transform.position = [
    obj.transform.position[0] + spawn[0],
    obj.transform.position[1] + spawn[1],
    obj.transform.position[2] + spawn[2],
  ];
  return obj;
}

export function createDemoScene(): SceneData {
  const floor = makeObject("Sol", [0, -0.8, 0]);
  floor.components.push(
    {
      type: "MeshComponent",
      enabled: true,
      mesh: { kind: "plane", size: 20.0 },
      material: createDefaultMaterial({ baseColor: [0.24, 0.26, 0.3], roughness: 0.88 }),
    },
    {
      type: "BoxColliderComponent",
      enabled: true,
      size: [20.0, 0.2, 20.0],
      offset: [0, 0, 0],
      isTrigger: false,
    },
  );

  const cube = makeObject("Cube", [-3, 2, 0]);
  cube.components.push(
    {
      type: "MeshComponent",
      enabled: true,
      mesh: { kind: "cube", size: 1.5 },
      material: createDefaultMaterial({ baseColor: [0.58, 0.62, 0.68], roughness: 0.68 }),
    },
    {
      type: "BoxColliderComponent",
      enabled: true,
      size: [1.5, 1.5, 1.5],
      offset: [0, 0, 0],
      isTrigger: false,
    },
    {
      type: "RigidBodyComponent",
      enabled: true,
      mass: 2.0,
      useGravity: true,
      isKinematic: false,
      restitution: 0.18,
      friction: 0.6,
      linearDamping: 0.02,
      velocity: [0, 0, 0],
    },
  );

  const sphere = makeObject("Sphère", [2.2, 0, 0]);
  sphere.components.push({
    type: "MeshComponent",
    enabled: true,
    mesh: { kind: "sphere", radius: 0.75, segments: 24, rings: 16 },
    material: createDefaultMaterial({ baseColor: [0.46, 0.56, 0.7], metallic: 0.35, roughness: 0.38 }),
  });

  const player = makeObject("Joueur FPS", [0, 0.2, 5]);
  player.components.push(
    {
      type: "BoxColliderComponent",
      enabled: true,
      size: [0.6, 1.8, 0.6],
      offset: [0, 0, 0],
      isTrigger: false,
    },
    {
      type: "RigidBodyComponent",
      enabled: true,
      mass: 70.0,
      useGravity: true,
      isKinematic: false,
      restitution: 0.0,
      friction: 0.85,
      linearDamping: 0.0,
      velocity: [0, 0, 0],
    },
    {
      type: "PlayerControllerComponent",
      enabled: true,
      walkSpeed: 4.5,
      sprintMultiplier: 1.65,
      jumpSpeed: 5.0,
      eyeHeight: 0.68,
      mouseSensitivity: 0.0025,
      fieldOfView: 75.0,
      interactionDistance: 2.8,
    },
    {
      type: "HealthComponent",
      enabled: true,
      maximum: 100,
      current: 100,
    },
    {
      type: "InventoryComponent",
      enabled: true,
      maxSlots: 12,
      stackLimit: 99,
      items: {},
    },
  );

  const door = makeObject("Porte interactive", [0, 0.2, 0], [0, 0, 0, 1], [1, 2, 0.16]);
  door.components.push(
    {
      type: "MeshComponent",
      enabled: true,
      mesh: { kind: "cube", size: 1.0 },
      material: createDefaultMaterial({ baseColor: [0.42, 0.27, 0.18], roughness: 0.72 }),
    },
    {
      type: "BoxColliderComponent",
      enabled: true,
      size: [1.0, 1.0, 1.0],
      offset: [0, 0, 0],
      isTrigger: false,
    },
    {
      type: "InteractableComponent",
      enabled: true,
      prompt: "Ouvrir la porte",
      maxDistance: 2.8,
      action: "toggle_door",
      openAngleDegrees: 90.0,
      isOpen: false,
      closedRotation: [0, 0, 0, 1],
    },
    {
      type: "LockedDoorComponent",
      enabled: true,
      requiredItemId: "cle_laboratoire",
      consumeKey: false,
      locked: true,
      lockedMessage: "La porte est verrouillée.",
      unlockedMessage: "La serrure s'ouvre.",
    },
  );

  const key = makeObject("Clé du laboratoire", [0.0, 0.8, 3.5]);
  key.components.push(
    {
      type: "MeshComponent",
      enabled: true,
      mesh: { kind: "cube", size: 0.3 },
      material: createDefaultMaterial({
        baseColor: [0.95, 0.72, 0.12],
        metallic: 0.8,
        roughness: 0.25,
        emissive: [0.35, 0.22, 0.02],
      }),
    },
    {
      type: "BoxColliderComponent",
      enabled: true,
      size: [0.4, 0.4, 0.4],
      offset: [0, 0, 0],
      isTrigger: true,
    },
    {
      type: "ItemPickupComponent",
      enabled: true,
      itemId: "cle_laboratoire",
      displayName: "Clé du laboratoire",
      quantity: 1,
    },
  );

  const monster = makeObject("Monstre IA", [4, 0, -2]);
  monster.components.push(
    {
      type: "MeshComponent",
      enabled: true,
      mesh: { kind: "sphere", radius: 0.65, segments: 20, rings: 14 },
      material: createDefaultMaterial({
        baseColor: [0.32, 0.055, 0.045],
        roughness: 0.9,
        emissive: [0.18, 0.02, 0.02],
      }),
    },
    {
      type: "BoxColliderComponent",
      enabled: true,
      size: [0.8, 1.6, 0.8],
      offset: [0, 0, 0],
      isTrigger: false,
    },
    {
      type: "RigidBodyComponent",
      enabled: true,
      mass: 80.0,
      useGravity: false,
      isKinematic: false,
      restitution: 0.05,
      friction: 0.6,
      linearDamping: 0.05,
      velocity: [0, 0, 0],
    },
    {
      type: "MonsterAIComponent",
      enabled: true,
      walkSpeed: 2.0,
      chaseSpeed: 4.0,
      sightRange: 14.0,
      fieldOfView: 105.0,
      hearingRange: 10.0,
      attackRange: 1.6,
      attackDamage: 15.0,
      attackCooldown: 1.2,
      searchDuration: 5.0,
      patrolPoints: [
        [4, 0, -2],
        [4, 0, 2],
        [2, 0, 2],
      ],
      state: "patrol",
      lastKnownPosition: null,
      stateTimer: 0,
      attackTimer: 0,
      patrolIndex: 0,
      lastDamage: 0,
    },
    {
      type: "HealthComponent",
      enabled: true,
      maximum: 150,
      current: 150,
    },
    {
      type: "AudioSourceComponent",
      enabled: true,
      soundPath: "procedural://monster_pulse",
      volume: 0.65,
      loop: true,
      spatial: true,
      minDistance: 1.5,
      maxDistance: 16.0,
      bus: "SFX",
      echoAmount: 0.25,
      echoDelayMs: 220,
    },
  );

  const sun = makeObject("Lumière directionnelle", [4, 8, 4]);
  sun.components.push({
    type: "DirectionalLightComponent",
    enabled: true,
    direction: [-0.45, -0.85, -0.35],
    color: [0.85, 0.9, 1.0],
    intensity: 2.2,
  });

  const lantern = makeObject("Lumière ponctuelle", [0, 2.2, 1.2]);
  lantern.components.push({
    type: "PointLightComponent",
    enabled: true,
    color: [1.0, 0.72, 0.45],
    intensity: 10.0,
    range: 14.0,
  });

  return {
    id: generateId(),
    name: "Scène de démonstration",
    objects: [floor, cube, sphere, player, door, key, monster, sun, lantern],
  };
}

export function createProjectTemplateScene(templateId: "demo_complete" | "horror_corridor" | "empty"): SceneData {
  if (templateId === "demo_complete") {
    return createDemoScene();
  }

  const floor = makeObject("Sol", [0, -0.8, 0]);
  floor.components.push(
    {
      type: "MeshComponent",
      enabled: true,
      mesh: { kind: "plane", size: 24.0 },
      material: createDefaultMaterial({ baseColor: [0.18, 0.2, 0.24], roughness: 0.9 }),
    },
    {
      type: "BoxColliderComponent",
      enabled: true,
      size: [24.0, 0.2, 24.0],
      offset: [0, 0, 0],
      isTrigger: false,
    },
  );

  const player = makeObject("Joueur FPS", [0, 0.2, 6.5]);
  player.components.push(
    {
      type: "BoxColliderComponent",
      enabled: true,
      size: [0.6, 1.8, 0.6],
      offset: [0, 0, 0],
      isTrigger: false,
    },
    {
      type: "RigidBodyComponent",
      enabled: true,
      mass: 70.0,
      useGravity: true,
      isKinematic: false,
      restitution: 0.0,
      friction: 0.85,
      linearDamping: 0.0,
      velocity: [0, 0, 0],
    },
    {
      type: "PlayerControllerComponent",
      enabled: true,
      walkSpeed: 4.5,
      sprintMultiplier: 1.65,
      jumpSpeed: 5.0,
      eyeHeight: 0.68,
      mouseSensitivity: 0.0025,
      fieldOfView: 75.0,
      interactionDistance: 2.8,
    },
    {
      type: "HealthComponent",
      enabled: true,
      maximum: 100,
      current: 100,
    },
    {
      type: "InventoryComponent",
      enabled: true,
      maxSlots: 12,
      stackLimit: 99,
      items: {},
    },
  );

  const dirLight = makeObject("Lumière directionnelle", [3, 7, 3]);
  dirLight.components.push({
    type: "DirectionalLightComponent",
    enabled: true,
    direction: [-0.4, -0.85, -0.3],
    color: [0.75, 0.82, 0.96],
    intensity: templateId === "empty" ? 2.0 : 0.85,
  });

  if (templateId === "empty") {
    return {
      id: generateId(),
      name: "Nouvelle scène",
      objects: [floor, player, dirLight],
    };
  }

  // horror_corridor
  const leftWall = makeObject("Mur Gauche", [-2.4, 1.2, 0], [0, 0, 0, 1], [0.25, 4.0, 18.0]);
  leftWall.components.push(
    {
      type: "MeshComponent",
      enabled: true,
      mesh: { kind: "cube", size: 1.0 },
      material: createDefaultMaterial({ baseColor: [0.26, 0.28, 0.31], roughness: 0.88, texturePath: "beton" }),
    },
    {
      type: "BoxColliderComponent",
      enabled: true,
      size: [1, 1, 1],
      offset: [0, 0, 0],
      isTrigger: false,
    },
  );

  const rightWall = makeObject("Mur Droit", [2.4, 1.2, 0], [0, 0, 0, 1], [0.25, 4.0, 18.0]);
  rightWall.components.push(
    {
      type: "MeshComponent",
      enabled: true,
      mesh: { kind: "cube", size: 1.0 },
      material: createDefaultMaterial({ baseColor: [0.26, 0.28, 0.31], roughness: 0.88, texturePath: "beton" }),
    },
    {
      type: "BoxColliderComponent",
      enabled: true,
      size: [1, 1, 1],
      offset: [0, 0, 0],
      isTrigger: false,
    },
  );

  const alarmLight = makeObject("Gyrophare Secours", [0, 2.7, 1.5]);
  alarmLight.components.push({
    type: "PointLightComponent",
    enabled: true,
    color: [1.0, 0.28, 0.18],
    intensity: 9.0,
    range: 11.0,
  });

  const endLight = makeObject("Éclairage Sortie", [0, 2.6, -5.5]);
  endLight.components.push({
    type: "PointLightComponent",
    enabled: true,
    color: [0.75, 0.9, 1.0],
    intensity: 7.5,
    range: 12.0,
  });

  const exitDoor = makeObject("Porte Secteur B", [0, 0.2, -3.5], [0, 0, 0, 1], [1.2, 2.2, 0.16]);
  exitDoor.components.push(
    {
      type: "MeshComponent",
      enabled: true,
      mesh: { kind: "cube", size: 1.0 },
      material: createDefaultMaterial({ baseColor: [0.35, 0.22, 0.16], roughness: 0.74 }),
    },
    {
      type: "BoxColliderComponent",
      enabled: true,
      size: [1, 1, 1],
      offset: [0, 0, 0],
      isTrigger: false,
    },
    {
      type: "InteractableComponent",
      enabled: true,
      prompt: "Ouvrir la porte blindée",
      maxDistance: 2.8,
      action: "toggle_door",
      openAngleDegrees: 90.0,
      isOpen: false,
      closedRotation: [0, 0, 0, 1],
    },
    {
      type: "LockedDoorComponent",
      enabled: true,
      requiredItemId: "badge_infirmerie",
      consumeKey: false,
      locked: true,
      lockedMessage: "Badge infirmerie requis.",
      unlockedMessage: "Verrou désactivé.",
    },
  );

  const badge = makeObject("Badge Infirmerie", [-1.4, 0.4, 2.5]);
  badge.components.push(
    {
      type: "MeshComponent",
      enabled: true,
      mesh: { kind: "cube", size: 0.28 },
      material: createDefaultMaterial({
        baseColor: [0.2, 0.85, 0.95],
        emissive: [0.15, 0.5, 0.65],
        metallic: 0.4,
        roughness: 0.3,
      }),
    },
    {
      type: "BoxColliderComponent",
      enabled: true,
      size: [0.45, 0.45, 0.45],
      offset: [0, 0, 0],
      isTrigger: true,
    },
    {
      type: "ItemPickupComponent",
      enabled: true,
      itemId: "badge_infirmerie",
      displayName: "Badge Infirmerie",
      quantity: 1,
    },
  );

  return {
    id: generateId(),
    name: "Couloir Secteur B",
    objects: [floor, leftWall, rightWall, player, dirLight, alarmLight, endLight, exitDoor, badge],
  };
}
