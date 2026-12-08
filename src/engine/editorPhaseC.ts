import {
  cloneScene,
  GameObjectData,
  generateId,
  SceneData,
} from "./types";

export interface UndoEntry {
  id: string;
  label: string;
  before: SceneData;
  after: SceneData;
  beforeSelectedIds: string[];
  afterSelectedIds: string[];
  timestamp: number;
}

export class WebUndoHistory {
  private undoStack: UndoEntry[] = [];
  private redoStack: UndoEntry[] = [];
  private maxEntries: number;
  private cleanIndex = 0;

  constructor(maxEntries = 100) {
    this.maxEntries = maxEntries;
  }

  get canUndo(): boolean {
    return this.undoStack.length > 0;
  }

  get canRedo(): boolean {
    return this.redoStack.length > 0;
  }

  get undoDepth(): number {
    return this.undoStack.length;
  }

  get redoDepth(): number {
    return this.redoStack.length;
  }

  get undoLabel(): string | null {
    return this.undoStack.length > 0 ? this.undoStack[this.undoStack.length - 1].label : null;
  }

  get redoLabel(): string | null {
    return this.redoStack.length > 0 ? this.redoStack[this.redoStack.length - 1].label : null;
  }

  get isDirty(): boolean {
    return this.undoStack.length !== this.cleanIndex;
  }

  markSaved(): void {
    this.cleanIndex = this.undoStack.length;
  }

  reset(): void {
    this.undoStack = [];
    this.redoStack = [];
    this.cleanIndex = 0;
  }

  record(
    label: string,
    before: SceneData,
    after: SceneData,
    beforeSelectedIds: string[],
    afterSelectedIds: string[],
  ): void {
    const entry: UndoEntry = {
      id: generateId(),
      label,
      before: cloneScene(before),
      after: cloneScene(after),
      beforeSelectedIds: [...beforeSelectedIds],
      afterSelectedIds: [...afterSelectedIds],
      timestamp: Date.now(),
    };
    this.undoStack.push(entry);
    if (this.undoStack.length > this.maxEntries) {
      this.undoStack.shift();
      this.cleanIndex = Math.max(-1, this.cleanIndex - 1);
    }
    this.redoStack = [];
  }

  undo(): { scene: SceneData; selectedIds: string[]; label: string } | null {
    const entry = this.undoStack.pop();
    if (!entry) return null;
    this.redoStack.push(entry);
    return {
      scene: cloneScene(entry.before),
      selectedIds: [...entry.beforeSelectedIds],
      label: entry.label,
    };
  }

  redo(): { scene: SceneData; selectedIds: string[]; label: string } | null {
    const entry = this.redoStack.pop();
    if (!entry) return null;
    this.undoStack.push(entry);
    return {
      scene: cloneScene(entry.after),
      selectedIds: [...entry.afterSelectedIds],
      label: entry.label,
    };
  }
}

export type ConsoleLogLevel = "info" | "warning" | "error";

export interface ConsoleLogEntry {
  id: string;
  timestamp: string;
  level: ConsoleLogLevel;
  source: string;
  message: string;
}

export function formatTimeStamp(date = new Date()): string {
  return date.toTimeString().slice(0, 8);
}

export type AssetKind = "scene" | "prefab" | "material" | "audio" | "folder";

export interface VirtualAssetEntry {
  guid: string;
  name: string;
  path: string;
  folder: string;
  kind: AssetKind;
  sha256Short: string;
  sizeBytes: number;
  favorite: boolean;
  dependencies: string[];
  payload?: string;
}

export interface PrefabDocument {
  format: "horror_engine_prefab";
  version: number;
  guid: string;
  name: string;
  createdAt: string;
  root: GameObjectData;
}

export interface PrefabOverrideSummary {
  field: string;
  instanceValue: string;
  prefabValue: string;
}

export function pseudoSha256Short(text: string): string {
  let h1 = 0x811c9dc5;
  let h2 = 0x9e3779b9;
  for (let i = 0; i < text.length; i++) {
    const c = text.charCodeAt(i);
    h1 ^= c;
    h1 = Math.imul(h1, 0x01000193);
    h2 ^= c + (i << 1);
    h2 = Math.imul(h2, 0x85ebca6b);
  }
  const a = (h1 >>> 0).toString(16).padStart(8, "0");
  const b = (h2 >>> 0).toString(16).padStart(8, "0");
  return `${a}${b}`;
}

export function cloneSubtreeWithFreshIds(
  source: GameObjectData,
  prefabMeta?: { prefabGuid: string; prefabName: string },
  preserveName = false,
): GameObjectData {
  const cloneNode = (node: GameObjectData, isRoot: boolean): GameObjectData => {
    const copy = JSON.parse(JSON.stringify(node)) as GameObjectData;
    const origId = node.id;
    copy.id = generateId();
    if (isRoot && !preserveName) {
      copy.name = node.name;
    }
    if (prefabMeta) {
      copy.prefabLink = {
        prefabGuid: prefabMeta.prefabGuid,
        prefabName: prefabMeta.prefabName,
        sourceNodeId: node.prefabLink?.sourceNodeId ?? origId,
      };
    } else {
      delete copy.prefabLink;
    }
    copy.children = node.children.map((ch) => cloneNode(ch, false));
    return copy;
  };
  return cloneNode(source, true);
}

export function createPrefabFromObject(obj: GameObjectData): PrefabDocument {
  const guid = generateId();
  const rootCopy = JSON.parse(JSON.stringify(obj)) as GameObjectData;
  delete rootCopy.prefabLink;
  const cleanTree = (node: GameObjectData) => {
    delete node.prefabLink;
    node.children.forEach(cleanTree);
  };
  cleanTree(rootCopy);
  return {
    format: "horror_engine_prefab",
    version: 1,
    guid,
    name: obj.name,
    createdAt: new Date().toISOString(),
    root: rootCopy,
  };
}

export function computePrefabOverrides(
  instance: GameObjectData,
  prefab: PrefabDocument,
): PrefabOverrideSummary[] {
  const overrides: PrefabOverrideSummary[] = [];
  const src = prefab.root;
  if (instance.name !== src.name) {
    overrides.push({ field: "Nom", instanceValue: instance.name, prefabValue: src.name });
  }
  if (instance.active !== src.active) {
    overrides.push({
      field: "Actif",
      instanceValue: String(instance.active),
      prefabValue: String(src.active),
    });
  }
  const vecDiff = (a: number[], b: number[]) =>
    a.some((v, idx) => Math.abs(v - (b[idx] ?? 0)) > 1e-3);
  if (vecDiff(instance.transform.rotation, src.transform.rotation)) {
    overrides.push({
      field: "Rotation",
      instanceValue: instance.transform.rotation.map((n) => n.toFixed(2)).join(", "),
      prefabValue: src.transform.rotation.map((n) => n.toFixed(2)).join(", "),
    });
  }
  if (vecDiff(instance.transform.scale, src.transform.scale)) {
    overrides.push({
      field: "Échelle",
      instanceValue: instance.transform.scale.map((n) => n.toFixed(2)).join(", "),
      prefabValue: src.transform.scale.map((n) => n.toFixed(2)).join(", "),
    });
  }
  if (JSON.stringify(instance.components) !== JSON.stringify(src.components)) {
    overrides.push({
      field: "Composants",
      instanceValue: `${instance.components.length} composant(s)`,
      prefabValue: `${src.components.length} composant(s)`,
    });
  }
  if (instance.children.length !== src.children.length) {
    overrides.push({
      field: "Enfants",
      instanceValue: `${instance.children.length} enfant(s)`,
      prefabValue: `${src.children.length} enfant(s)`,
    });
  }
  return overrides;
}

export function applyOverridesToPrefab(
  instance: GameObjectData,
  prefab: PrefabDocument,
): PrefabDocument {
  const updatedRoot = JSON.parse(JSON.stringify(instance)) as GameObjectData;
  // Preserve prefab root's default local position, propagate all other structure/components/scale/rot
  updatedRoot.transform.position = [...prefab.root.transform.position];
  const stripLinks = (n: GameObjectData) => {
    delete n.prefabLink;
    n.children.forEach(stripLinks);
  };
  stripLinks(updatedRoot);
  return {
    ...prefab,
    name: instance.name,
    root: updatedRoot,
  };
}

export function propagatePrefabToScene(
  scene: SceneData,
  prefab: PrefabDocument,
  excludeInstanceId?: string,
): number {
  let updatedCount = 0;
  const walk = (list: GameObjectData[]): GameObjectData[] =>
    list.map((obj) => {
      if (obj.id !== excludeInstanceId && obj.prefabLink?.prefabGuid === prefab.guid) {
        const prevPos = [...obj.transform.position] as [number, number, number];
        const fresh = cloneSubtreeWithFreshIds(prefab.root, {
          prefabGuid: prefab.guid,
          prefabName: prefab.name,
        });
        fresh.id = obj.id;
        fresh.transform.position = prevPos;
        updatedCount += 1;
        return fresh;
      }
      return {
        ...obj,
        children: walk(obj.children),
      };
    });
  scene.objects = walk(scene.objects);
  return updatedCount;
}

export interface ShortcutItem {
  action: string;
  label: string;
  binding: string;
}

export const DEFAULT_KEYMAP: ShortcutItem[] = [
  { action: "undo", label: "Annuler", binding: "Ctrl+Z" },
  { action: "redo", label: "Rétablir", binding: "Ctrl+Y" },
  { action: "save", label: "Sauvegarder la scène", binding: "Ctrl+S" },
  { action: "duplicate", label: "Dupliquer l'objet", binding: "Ctrl+D" },
  { action: "group", label: "Grouper la sélection", binding: "Ctrl+G" },
  { action: "focus", label: "Cadrer la sélection", binding: "F" },
  { action: "move", label: "Outil Déplacer", binding: "W" },
  { action: "rotate", label: "Outil Rotation", binding: "E" },
  { action: "scale", label: "Outil Échelle", binding: "R" },
  { action: "delete", label: "Supprimer l'objet", binding: "Suppr" },
];

export type ProjectTemplateId = "demo_complete" | "horror_corridor" | "empty";

export interface ProjectTemplateInfo {
  id: ProjectTemplateId;
  name: string;
  description: string;
  sceneName: string;
}

export const PROJECT_TEMPLATES: ProjectTemplateInfo[] = [
  {
    id: "demo_complete",
    name: "Démo complète",
    description: "Scène complète avec joueur FPS, porte verrouillée, clé, monstre IA et physique.",
    sceneName: "Scène de démonstration",
  },
  {
    id: "horror_corridor",
    name: "Couloir horreur FPS",
    description: "Couloir sombre d'hôpital abandonné avec éclairage de secours, clé et entité.",
    sceneName: "Couloir Secteur B",
  },
  {
    id: "empty",
    name: "Projet vide",
    description: "Scène minimale propre : sol, lumière directionnelle et contrôleur joueur.",
    sceneName: "Nouvelle scène",
  },
];

export function createInitialVirtualAssets(): {
  assets: VirtualAssetEntry[];
  prefabs: Record<string, PrefabDocument>;
} {
  const lanternPrefabObj: GameObjectData = {
    id: "prefab-lantern-root",
    name: "Lanterne Murale",
    active: true,
    transform: { position: [0, 0, 0], rotation: [0, 0, 0, 1], scale: [1, 1, 1] },
    components: [
      {
        type: "PointLightComponent",
        enabled: true,
        color: [1.0, 0.72, 0.42],
        intensity: 11.0,
        range: 13.0,
      },
      {
        type: "MeshComponent",
        enabled: true,
        mesh: { kind: "sphere", radius: 0.2, segments: 16, rings: 12 },
        material: {
          baseColor: [1.0, 0.85, 0.55],
          metallic: 0.1,
          roughness: 0.25,
          emissive: [1.2, 0.75, 0.3],
          texturePath: null,
          uvTiling: [1, 1],
        },
      },
    ],
    children: [],
  };

  const cratePrefabObj: GameObjectData = {
    id: "prefab-crate-root",
    name: "Caisse Industrielle",
    active: true,
    transform: { position: [0, 0.5, 0], rotation: [0, 0, 0, 1], scale: [1, 1, 1] },
    components: [
      {
        type: "MeshComponent",
        enabled: true,
        mesh: { kind: "cube", size: 1.0 },
        material: {
          baseColor: [0.46, 0.34, 0.22],
          metallic: 0.1,
          roughness: 0.8,
          emissive: [0, 0, 0],
          texturePath: "bois",
          uvTiling: [1, 1],
        },
      },
      {
        type: "BoxColliderComponent",
        enabled: true,
        size: [1, 1, 1],
        offset: [0, 0, 0],
        isTrigger: false,
      },
      {
        type: "RigidBodyComponent",
        enabled: true,
        mass: 4.5,
        useGravity: true,
        isKinematic: false,
        restitution: 0.08,
        friction: 0.75,
        linearDamping: 0.04,
        velocity: [0, 0, 0],
      },
    ],
    children: [],
  };

  const lanternDoc = createPrefabFromObject(lanternPrefabObj);
  lanternDoc.guid = "8f2a10c4-4b20-4f7c-91a0-100000000001";
  const crateDoc = createPrefabFromObject(cratePrefabObj);
  crateDoc.guid = "8f2a10c4-4b20-4f7c-91a0-100000000002";

  const assets: VirtualAssetEntry[] = [
    {
      guid: "1a40b901-1000-4a10-8000-000000000001",
      name: "scene_demo.scene.json",
      path: "Assets/Scenes/scene_demo.scene.json",
      folder: "Assets/Scenes",
      kind: "scene",
      sha256Short: pseudoSha256Short("scene_demo"),
      sizeBytes: 6420,
      favorite: true,
      dependencies: [lanternDoc.guid, crateDoc.guid],
    },
    {
      guid: "1a40b901-1000-4a10-8000-000000000002",
      name: "couloir_secteur_b.scene.json",
      path: "Assets/Scenes/couloir_secteur_b.scene.json",
      folder: "Assets/Scenes",
      kind: "scene",
      sha256Short: pseudoSha256Short("couloir_secteur_b"),
      sizeBytes: 5180,
      favorite: false,
      dependencies: [lanternDoc.guid],
    },
    {
      guid: lanternDoc.guid,
      name: "Lanterne_Murale.prefab.json",
      path: "Assets/Prefabs/Lanterne_Murale.prefab.json",
      folder: "Assets/Prefabs",
      kind: "prefab",
      sha256Short: pseudoSha256Short(JSON.stringify(lanternDoc)),
      sizeBytes: JSON.stringify(lanternDoc).length,
      favorite: true,
      dependencies: [],
    },
    {
      guid: crateDoc.guid,
      name: "Caisse_Industrielle.prefab.json",
      path: "Assets/Prefabs/Caisse_Industrielle.prefab.json",
      folder: "Assets/Prefabs",
      kind: "prefab",
      sha256Short: pseudoSha256Short(JSON.stringify(crateDoc)),
      sizeBytes: JSON.stringify(crateDoc).length,
      favorite: false,
      dependencies: ["2b50c111-2000-4b20-8000-000000000001"],
    },
    {
      guid: "2b50c111-2000-4b20-8000-000000000001",
      name: "Bois_Vieilli.mat.json",
      path: "Assets/Materials/Bois_Vieilli.mat.json",
      folder: "Assets/Materials",
      kind: "material",
      sha256Short: pseudoSha256Short("Bois_Vieilli"),
      sizeBytes: 420,
      favorite: false,
      dependencies: [],
    },
    {
      guid: "3c60d222-3000-4c30-8000-000000000001",
      name: "ambiance_secteur_b.ogg",
      path: "Assets/Audio/ambiance_secteur_b.ogg",
      folder: "Assets/Audio",
      kind: "audio",
      sha256Short: pseudoSha256Short("ambiance_secteur_b"),
      sizeBytes: 184320,
      favorite: false,
      dependencies: [],
    },
  ];

  return {
    assets,
    prefabs: {
      [lanternDoc.guid]: lanternDoc,
      [crateDoc.guid]: crateDoc,
    },
  };
}
