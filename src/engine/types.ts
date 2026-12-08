export type Vec3 = [number, number, number];
export type Vec2 = [number, number];
export type Quat = [number, number, number, number]; // x, y, z, w

export type MeshPrimitiveKind = "cube" | "sphere" | "cylinder" | "plane" | "custom";

export interface MaterialData {
  baseColor: Vec3; // 0..1 RGB
  metallic: number; // 0..1
  roughness: number; // 0.04..1
  emissive: Vec3; // 0..100 RGB
  texturePath: string | null;
  uvTiling: Vec2;
}

export interface CustomMeshGeometry {
  name: string;
  positions: Vec3[];
  indices: number[];
  normals: Vec3[];
  uvs: Vec2[];
}

export interface MeshDescriptor {
  kind: MeshPrimitiveKind;
  size?: number;
  radius?: number;
  height?: number;
  segments?: number;
  rings?: number;
  custom?: CustomMeshGeometry;
}

export interface MeshComponentData {
  type: "MeshComponent";
  enabled: boolean;
  mesh: MeshDescriptor;
  material: MaterialData;
}

export interface DirectionalLightComponentData {
  type: "DirectionalLightComponent";
  enabled: boolean;
  direction: Vec3;
  color: Vec3;
  intensity: number;
}

export interface PointLightComponentData {
  type: "PointLightComponent";
  enabled: boolean;
  color: Vec3;
  intensity: number;
  range: number;
}

export type AudioBus = "SFX" | "AMBIANCE";

export interface AudioSourceComponentData {
  type: "AudioSourceComponent";
  enabled: boolean;
  soundPath: string;
  volume: number;
  loop: boolean;
  spatial: boolean;
  minDistance: number;
  maxDistance: number;
  bus: AudioBus;
  echoAmount: number;
  echoDelayMs: number;
}

export interface BoxColliderComponentData {
  type: "BoxColliderComponent";
  enabled: boolean;
  size: Vec3;
  offset: Vec3;
  isTrigger: boolean;
}

export interface RigidBodyComponentData {
  type: "RigidBodyComponent";
  enabled: boolean;
  mass: number;
  useGravity: boolean;
  isKinematic: boolean;
  restitution: number;
  friction: number;
  linearDamping: number;
  velocity: Vec3;
}

export interface PlayerControllerComponentData {
  type: "PlayerControllerComponent";
  enabled: boolean;
  walkSpeed: number;
  sprintMultiplier: number;
  jumpSpeed: number;
  eyeHeight: number;
  mouseSensitivity: number;
  fieldOfView: number;
  interactionDistance: number;
}

export interface InteractableComponentData {
  type: "InteractableComponent";
  enabled: boolean;
  prompt: string;
  maxDistance: number;
  action: "toggle_door" | "toggle_active";
  openAngleDegrees: number;
  isOpen: boolean;
  closedRotation?: Quat;
}

export type MonsterAIState = "patrol" | "suspicion" | "search" | "chase" | "attack";

export interface MonsterAIComponentData {
  type: "MonsterAIComponent";
  enabled: boolean;
  walkSpeed: number;
  chaseSpeed: number;
  sightRange: number;
  fieldOfView: number;
  hearingRange: number;
  attackRange: number;
  attackDamage: number;
  attackCooldown: number;
  searchDuration: number;
  patrolPoints: Vec3[];
  // runtime state
  state: MonsterAIState;
  lastKnownPosition: Vec3 | null;
  stateTimer: number;
  attackTimer: number;
  patrolIndex: number;
  lastDamage: number;
}

export interface HealthComponentData {
  type: "HealthComponent";
  enabled: boolean;
  maximum: number;
  current: number;
}

export interface InventoryComponentData {
  type: "InventoryComponent";
  enabled: boolean;
  maxSlots: number;
  stackLimit: number;
  items: Record<string, number>;
}

export interface ItemPickupComponentData {
  type: "ItemPickupComponent";
  enabled: boolean;
  itemId: string;
  displayName: string;
  quantity: number;
}

export interface LockedDoorComponentData {
  type: "LockedDoorComponent";
  enabled: boolean;
  requiredItemId: string;
  consumeKey: boolean;
  locked: boolean;
  lockedMessage: string;
  unlockedMessage: string;
}

export type EngineComponent =
  | MeshComponentData
  | DirectionalLightComponentData
  | PointLightComponentData
  | AudioSourceComponentData
  | BoxColliderComponentData
  | RigidBodyComponentData
  | PlayerControllerComponentData
  | InteractableComponentData
  | MonsterAIComponentData
  | HealthComponentData
  | InventoryComponentData
  | ItemPickupComponentData
  | LockedDoorComponentData;

export interface TransformData {
  position: Vec3;
  rotation: Quat;
  scale: Vec3;
}

export interface PrefabLinkData {
  prefabGuid: string;
  prefabName: string;
  sourceNodeId: string;
}

export interface GameObjectData {
  id: string;
  name: string;
  active: boolean;
  transform: TransformData;
  components: EngineComponent[];
  children: GameObjectData[];
  prefabLink?: PrefabLinkData;
}

export interface SceneData {
  id: string;
  name: string;
  objects: GameObjectData[];
}

export type TransformMode = "Déplacer" | "Tourner" | "Échelle";
export type TransformAxis = "X" | "Y" | "Z" | "XYZ";
export type CoordinateSpace = "Local" | "Monde";
export type ParticleStyle = "Poussière" | "Fumée" | "Braises";
export type ViewportViewMode = "lit" | "wireframe" | "unlit" | "colliders";
export type CameraPreset = "perspective" | "top" | "front" | "right";
export type PlaybackMode = "edit" | "play" | "simulate";

export type ObjectKind =
  | "empty"
  | "cube"
  | "sphere"
  | "cylinder"
  | "floor"
  | "wall"
  | "door"
  | "light"
  | "directional_light"
  | "camera"
  | "monster";

export interface EditorSettings {
  mode: TransformMode;
  axis: TransformAxis;
  coordinateSpace: CoordinateSpace;
  snapEnabled: boolean;
  snapTranslate: number;
  snapRotateDegrees: number;
  snapScale: number;
  shadowsEnabled: boolean;
  pointShadowsEnabled: boolean;
  environmentEnabled: boolean;
  environmentIntensity: number;
  environmentPath: string;
  environmentStatus: string;
  skyboxEnabled: boolean;
  fogEnabled: boolean;
  fogColor: Vec3;
  fogStart: number;
  fogEnd: number;
  particlesEnabled: boolean;
  particleStyle: ParticleStyle;
  particleCount: number;
  postprocessEnabled: boolean;
  vignetteIntensity: number;
  filmGrainIntensity: number;
  bloomEnabled: boolean;
  bloomIntensity: number;
  volumetricFogEnabled: boolean;
  volumetricFogDensity: number;
}

export function createDefaultEditorSettings(): EditorSettings {
  return {
    mode: "Déplacer",
    axis: "XYZ",
    coordinateSpace: "Monde",
    snapEnabled: false,
    snapTranslate: 0.25,
    snapRotateDegrees: 15.0,
    snapScale: 0.1,
    shadowsEnabled: true,
    pointShadowsEnabled: true,
    environmentEnabled: true,
    environmentIntensity: 0.35,
    environmentPath: "",
    environmentStatus: "Environnement procédural actif",
    skyboxEnabled: true,
    fogEnabled: true,
    fogColor: [0.035, 0.045, 0.065],
    fogStart: 8.0,
    fogEnd: 45.0,
    particlesEnabled: true,
    particleStyle: "Poussière",
    particleCount: 100,
    postprocessEnabled: true,
    vignetteIntensity: 0.32,
    filmGrainIntensity: 0.035,
    bloomEnabled: true,
    bloomIntensity: 0.85,
    volumetricFogEnabled: true,
    volumetricFogDensity: 0.035,
  };
}

export function generateId(): string {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return crypto.randomUUID();
  }
  return "id-" + Math.random().toString(36).slice(2, 11) + "-" + Date.now().toString(36);
}

export function createDefaultMaterial(overrides?: Partial<MaterialData>): MaterialData {
  return {
    baseColor: [0.72, 0.76, 0.82],
    metallic: 0.0,
    roughness: 0.72,
    emissive: [0.0, 0.0, 0.0],
    texturePath: null,
    uvTiling: [1.0, 1.0],
    ...overrides,
  };
}

// --- Math Utilities ---
export function vec3Add(a: Vec3, b: Vec3): Vec3 {
  return [a[0] + b[0], a[1] + b[1], a[2] + b[2]];
}

export function vec3Sub(a: Vec3, b: Vec3): Vec3 {
  return [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
}

export function vec3Scale(a: Vec3, s: number): Vec3 {
  return [a[0] * s, a[1] * s, a[2] * s];
}

export function vec3Dot(a: Vec3, b: Vec3): number {
  return a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
}

export function vec3LengthSq(a: Vec3): number {
  return a[0] * a[0] + a[1] * a[1] + a[2] * a[2];
}

export function vec3Length(a: Vec3): number {
  return Math.sqrt(vec3LengthSq(a));
}

export function vec3Normalize(a: Vec3): Vec3 {
  const len = vec3Length(a);
  if (len <= 1e-12) return [0, 0, 0];
  return [a[0] / len, a[1] / len, a[2] / len];
}

export function quatNormalize(q: Quat): Quat {
  const len = Math.sqrt(q[0] * q[0] + q[1] * q[1] + q[2] * q[2] + q[3] * q[3]);
  if (len <= 1e-12) return [0, 0, 0, 1];
  return [q[0] / len, q[1] / len, q[2] / len, q[3] / len];
}

export function quatMultiply(a: Quat, b: Quat): Quat {
  const [ax, ay, az, aw] = a;
  const [bx, by, bz, bw] = b;
  return [
    aw * bx + ax * bw + ay * bz - az * by,
    aw * by - ax * bz + ay * bw + az * bx,
    aw * bz + ax * by - ay * bx + az * bw,
    aw * bw - ax * bx - ay * by - az * bz,
  ];
}

export function quatFromAxisAngle(axis: Vec3, angleRad: number): Quat {
  const n = vec3Normalize(axis);
  const half = angleRad * 0.5;
  const s = Math.sin(half);
  return quatNormalize([n[0] * s, n[1] * s, n[2] * s, Math.cos(half)]);
}

export function rotateVec3ByQuat(v: Vec3, q: Quat): Vec3 {
  const [qx, qy, qz, qw] = quatNormalize(q);
  const [vx, vy, vz] = v;
  const ix = qw * vx + qy * vz - qz * vy;
  const iy = qw * vy + qz * vx - qx * vz;
  const iz = qw * vz + qx * vy - qy * vx;
  const iw = -qx * vx - qy * vy - qz * vz;
  return [
    ix * qw + iw * -qx + iy * -qz - iz * -qy,
    iy * qw + iw * -qy + iz * -qx - ix * -qz,
    iz * qw + iw * -qz + ix * -qy - iy * -qx,
  ];
}

// Scene tree helpers
export function iterSceneObjects(scene: SceneData): GameObjectData[] {
  const result: GameObjectData[] = [];
  const visit = (obj: GameObjectData) => {
    result.push(obj);
    for (const child of obj.children) visit(child);
  };
  for (const root of scene.objects) visit(root);
  return result;
}

export function findObjectById(
  scene: SceneData,
  id: string | null | undefined,
): { obj: GameObjectData; parent: GameObjectData | null } | null {
  if (!id) return null;
  const search = (list: GameObjectData[], parent: GameObjectData | null): { obj: GameObjectData; parent: GameObjectData | null } | null => {
    for (const item of list) {
      if (item.id === id) return { obj: item, parent };
      const nested = search(item.children, item);
      if (nested) return nested;
    }
    return null;
  };
  return search(scene.objects, null);
}

export function isHierarchyActive(scene: SceneData, targetId: string): boolean {
  const walk = (list: GameObjectData[], parentActive: boolean): boolean | null => {
    for (const item of list) {
      const effective = parentActive && item.active;
      if (item.id === targetId) return effective;
      const found = walk(item.children, effective);
      if (found !== null) return found;
    }
    return null;
  };
  return walk(scene.objects, true) ?? false;
}

export function getWorldTransform(
  scene: SceneData,
  targetId: string,
): { position: Vec3; rotation: Quat; scale: Vec3 } | null {
  const path: GameObjectData[] = [];
  const buildPath = (list: GameObjectData[]): boolean => {
    for (const item of list) {
      path.push(item);
      if (item.id === targetId) return true;
      if (buildPath(item.children)) return true;
      path.pop();
    }
    return false;
  };
  if (!buildPath(scene.objects)) return null;

  let pos: Vec3 = [0, 0, 0];
  let rot: Quat = [0, 0, 0, 1];
  let scale: Vec3 = [1, 1, 1];

  for (const node of path) {
    const scaledLocal: Vec3 = [
      node.transform.position[0] * scale[0],
      node.transform.position[1] * scale[1],
      node.transform.position[2] * scale[2],
    ];
    const rotatedLocal = rotateVec3ByQuat(scaledLocal, rot);
    pos = vec3Add(pos, rotatedLocal);
    rot = quatNormalize(quatMultiply(rot, node.transform.rotation));
    scale = [
      scale[0] * node.transform.scale[0],
      scale[1] * node.transform.scale[1],
      scale[2] * node.transform.scale[2],
    ];
  }
  return { position: pos, rotation: rot, scale };
}

export function setWorldPosition(scene: SceneData, targetId: string, worldPos: Vec3): void {
  const found = findObjectById(scene, targetId);
  if (!found) return;
  if (!found.parent) {
    found.obj.transform.position = [...worldPos];
    return;
  }
  const parentWorld = getWorldTransform(scene, found.parent.id);
  if (!parentWorld) return;
  const invRot: Quat = [-parentWorld.rotation[0], -parentWorld.rotation[1], -parentWorld.rotation[2], parentWorld.rotation[3]];
  const diff = vec3Sub(worldPos, parentWorld.position);
  const unrotated = rotateVec3ByQuat(diff, invRot);
  found.obj.transform.position = [
    unrotated[0] / (Math.abs(parentWorld.scale[0]) > 1e-8 ? parentWorld.scale[0] : 1),
    unrotated[1] / (Math.abs(parentWorld.scale[1]) > 1e-8 ? parentWorld.scale[1] : 1),
    unrotated[2] / (Math.abs(parentWorld.scale[2]) > 1e-8 ? parentWorld.scale[2] : 1),
  ];
}

export function getComponent<T extends EngineComponent["type"]>(
  obj: GameObjectData,
  type: T,
): Extract<EngineComponent, { type: T }> | undefined {
  return obj.components.find((c) => c.type === type) as Extract<EngineComponent, { type: T }> | undefined;
}

export function cloneScene(scene: SceneData): SceneData {
  return JSON.parse(JSON.stringify(scene)) as SceneData;
}
