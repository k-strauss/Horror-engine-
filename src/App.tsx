import React, { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  Camera,
  FolderKanban,
  Keyboard,
  Pause,
  Play,
  Redo2,
  Save,
  SkipForward,
  Square,
  Undo2,
} from "lucide-react";
import {
  CameraPreset,
  cloneScene,
  createDefaultEditorSettings,
  EditorSettings,
  findObjectById,
  GameObjectData,
  generateId,
  getComponent,
  iterSceneObjects,
  ObjectKind,
  PlaybackMode,
  Quat,
  SceneData,
  TransformData,
  Vec3,
  ViewportViewMode,
} from "./engine/types";
import {
  createDemoScene,
  createEditorObject,
  createProjectTemplateScene,
} from "./engine/objectFactory";
import { PhysicsSystem } from "./engine/physics";
import { FPSHudSnapshot, MonsterAISystem } from "./engine/gameplay";
import { SceneSerializer } from "./engine/serialization";
import { ProceduralAudioEngine } from "./engine/audio";
import {
  applyOverridesToPrefab,
  cloneSubtreeWithFreshIds,
  computePrefabOverrides,
  ConsoleLogEntry,
  ConsoleLogLevel,
  createInitialVirtualAssets,
  createPrefabFromObject,
  DEFAULT_KEYMAP,
  formatTimeStamp,
  PrefabDocument,
  ProjectTemplateId,
  propagatePrefabToScene,
  pseudoSha256Short,
  ShortcutItem,
  VirtualAssetEntry,
  WebUndoHistory,
} from "./engine/editorPhaseC";
import { Viewport3D } from "./components/Viewport3D";
import { HierarchyPanel } from "./components/HierarchyPanel";
import { InspectorPanel } from "./components/InspectorPanel";
import { BottomDockTab, PhaseCBottomDock } from "./components/PhaseCBottomDock";
import {
  KeymapModal,
  ProjectManagerModal,
  UnsavedChangesModal,
} from "./components/EditorModals";
import { PlayHud } from "./components/PlayHud";

const LOCAL_STORAGE_KEY = "horror_engine_scene_v7";
const KEYMAP_STORAGE_KEY = "horror_engine_keymap_v1";
const RECENT_STORAGE_KEY = "horror_engine_recent_v1";

export const App: React.FC = () => {
  const sceneRef = useRef<SceneData>(createDemoScene());
  const preRuntimeSnapshotRef = useRef<SceneData | null>(null);
  const undoHistoryRef = useRef<WebUndoHistory>(new WebUndoHistory(100));

  const [sceneRevision, setSceneRevision] = useState(0);
  const [uiTick, setUiTick] = useState(0);

  const [selectedIds, setSelectedIds] = useState<string[]>([]);
  const [settings, setSettings] = useState<EditorSettings>(createDefaultEditorSettings);
  const [playbackMode, setPlaybackMode] = useState<PlaybackMode>("edit");
  const [simulationPaused, setSimulationPaused] = useState(false);
  const [stepTrigger, setStepTrigger] = useState(0);
  const [playStatus, setPlayStatus] = useState("");
  const [fileStatus, setFileStatus] = useState("Aucun fichier chargé");

  const [viewMode, setViewMode] = useState<ViewportViewMode>("lit");
  const [cameraPreset, setCameraPreset] = useState<CameraPreset>("perspective");
  const [cameraPresetTick, setCameraPresetTick] = useState(0);
  const [focusTrigger, setFocusTrigger] = useState(0);

  const [hierarchyCollapsed, setHierarchyCollapsed] = useState(false);
  const [inspectorCollapsed, setInspectorCollapsed] = useState(false);
  const [bottomDockCollapsed, setBottomDockCollapsed] = useState(false);
  const [bottomDockTab, setBottomDockTab] = useState<BottomDockTab>("assets");
  const [customPanoramaUrl, setCustomPanoramaUrl] = useState<string | null>(null);
  const newObjectIndexRef = useRef(iterSceneObjects(sceneRef.current).length);

  // Phase C Assets, Prefabs, Console, Modals & Keymap
  const initialVirtual = useMemo(() => createInitialVirtualAssets(), []);
  const [assets, setAssets] = useState<VirtualAssetEntry[]>(initialVirtual.assets);
  const [prefabs, setPrefabs] = useState<Record<string, PrefabDocument>>(initialVirtual.prefabs);
  const [logs, setLogs] = useState<ConsoleLogEntry[]>(() => [
    {
      id: generateId(),
      timestamp: formatTimeStamp(),
      level: "info",
      source: "Éditeur",
      message: "Session Phase C initialisée (WebGL + Runtime isolé).",
    },
  ]);

  const [projectModalOpen, setProjectModalOpen] = useState(false);
  const [keymapModalOpen, setKeymapModalOpen] = useState(false);
  const [pendingTemplateSwitch, setPendingTemplateSwitch] = useState<ProjectTemplateId | null>(null);

  const [shortcuts, setShortcuts] = useState<ShortcutItem[]>(() => {
    try {
      const saved = localStorage.getItem(KEYMAP_STORAGE_KEY);
      if (saved) return JSON.parse(saved) as ShortcutItem[];
    } catch {
      // ignore storage errors
    }
    return DEFAULT_KEYMAP;
  });

  const [recentProjects, setRecentProjects] = useState<
    Array<{ name: string; template: ProjectTemplateId; updatedAt: string }>
  >(() => {
    try {
      const saved = localStorage.getItem(RECENT_STORAGE_KEY);
      if (saved) return JSON.parse(saved) as Array<{ name: string; template: ProjectTemplateId; updatedAt: string }>;
    } catch {
      // ignore
    }
    return [{ name: "Scène de démonstration", template: "demo_complete", updatedAt: formatTimeStamp() }];
  });

  const physicsRef = useRef(new PhysicsSystem());
  const aiRef = useRef(new MonsterAISystem());
  const audioRef = useRef(new ProceduralAudioEngine());

  const [physicsEnabled, setPhysicsEnabled] = useState(false);
  const [physicsGravity, setPhysicsGravity] = useState<Vec3>([0, -9.81, 0]);
  const [audioMaster, setAudioMaster] = useState(0.85);
  const [audioSfx, setAudioSfx] = useState(1.0);
  const [audioAmbiance, setAudioAmbiance] = useState(0.7);
  const [audioMusic, setAudioMusic] = useState(0.5);
  const [musicPlaying, setMusicPlaying] = useState(false);
  const [metrics, setMetrics] = useState({ fps: 60, frameMs: 16.6 });

  const [hud, setHud] = useState<FPSHudSnapshot>({
    prompt: "",
    lastInteraction: "",
    healthCurrent: 100,
    healthMax: 100,
    inventoryItems: [],
    monsterState: null,
    isDead: false,
  });

  const appendLog = useCallback((level: ConsoleLogLevel, source: string, message: string) => {
    setLogs((prev) => [
      { id: generateId(), timestamp: formatTimeStamp(), level, source, message },
      ...prev.slice(0, 199),
    ]);
  }, []);

  useEffect(() => {
    physicsRef.current.enabled = physicsEnabled;
  }, [physicsEnabled]);

  useEffect(() => {
    return () => {
      audioRef.current.dispose();
    };
  }, []);

  const primarySelectedId = selectedIds.length > 0 ? selectedIds[selectedIds.length - 1] : null;
  const primaryObject = useMemo(() => {
    void uiTick;
    void sceneRevision;
    return findObjectById(sceneRef.current, primarySelectedId)?.obj ?? null;
  }, [primarySelectedId, uiTick, sceneRevision]);

  const linkedPrefab = useMemo(() => {
    if (!primaryObject?.prefabLink) return null;
    return prefabs[primaryObject.prefabLink.prefabGuid] ?? null;
  }, [primaryObject, prefabs]);

  const prefabOverrides = useMemo(() => {
    void uiTick;
    void sceneRevision;
    if (!primaryObject || !linkedPrefab) return [];
    return computePrefabOverrides(primaryObject, linkedPrefab);
  }, [primaryObject, linkedPrefab, uiTick, sceneRevision]);

  const sceneStats = useMemo(() => {
    void uiTick;
    void sceneRevision;
    const all = iterSceneObjects(sceneRef.current);
    let meshes = 0;
    let lights = 0;
    let colliders = 0;
    for (const o of all) {
      if (getComponent(o, "MeshComponent")) meshes += 1;
      if (getComponent(o, "PointLightComponent") || getComponent(o, "DirectionalLightComponent")) lights += 1;
      if (getComponent(o, "BoxColliderComponent")) colliders += 1;
    }
    return { total: all.length, meshes, lights, colliders };
  }, [uiTick, sceneRevision]);

  const commitSceneAction = useCallback(
    (label: string, mutator: (draft: SceneData) => string[] | void, rebuildScene = true) => {
      const before = cloneScene(sceneRef.current);
      const beforeSel = [...selectedIds];
      const nextSel = mutator(sceneRef.current);
      const after = cloneScene(sceneRef.current);
      const finalSel = Array.isArray(nextSel) ? nextSel : [...selectedIds];
      undoHistoryRef.current.record(label, before, after, beforeSel, finalSel);
      if (Array.isArray(nextSel)) setSelectedIds(nextSel);
      if (rebuildScene) setSceneRevision((r) => r + 1);
      else setUiTick((t) => t + 1);
    },
    [selectedIds],
  );

  const handleSelect = useCallback((id: string | null, additive: boolean) => {
    if (!id) {
      if (!additive) setSelectedIds([]);
      return;
    }
    setSelectedIds((prev) => {
      if (!additive) return [id];
      if (prev.includes(id)) return prev.filter((x) => x !== id);
      return [...prev, id];
    });
  }, []);

  const handleUndo = useCallback(() => {
    if (playbackMode !== "edit") return;
    const res = undoHistoryRef.current.undo();
    if (!res) return;
    sceneRef.current = res.scene;
    setSelectedIds(res.selectedIds);
    setSceneRevision((r) => r + 1);
    appendLog("info", "Historique", `Annulé : ${res.label}`);
  }, [playbackMode, appendLog]);

  const handleRedo = useCallback(() => {
    if (playbackMode !== "edit") return;
    const res = undoHistoryRef.current.redo();
    if (!res) return;
    sceneRef.current = res.scene;
    setSelectedIds(res.selectedIds);
    setSceneRevision((r) => r + 1);
    appendLog("info", "Historique", `Rétabli : ${res.label}`);
  }, [playbackMode, appendLog]);

  const handleCreateObject = useCallback(
    (kind: ObjectKind) => {
      newObjectIndexRef.current += 1;
      const obj = createEditorObject(kind, newObjectIndexRef.current);
      commitSceneAction(`Créer ${obj.name}`, (draft) => {
        draft.objects.push(obj);
        return [obj.id];
      });
      appendLog("info", "Hiérarchie", `Objet ajouté : ${obj.name}`);
    },
    [commitSceneAction, appendLog],
  );

  const handleDeleteSelected = useCallback(() => {
    if (selectedIds.length === 0) return;
    const selSet = new Set(selectedIds);
    commitSceneAction(`Supprimer (${selectedIds.length})`, (draft) => {
      const prune = (list: GameObjectData[]): GameObjectData[] =>
        list
          .filter((item) => !selSet.has(item.id))
          .map((item) => ({ ...item, children: prune(item.children) }));
      draft.objects = prune(draft.objects);
      return [];
    });
    appendLog("info", "Hiérarchie", `${selectedIds.length} objet(s) supprimé(s).`);
  }, [selectedIds, commitSceneAction, appendLog]);

  const handleDuplicateSelected = useCallback(() => {
    if (selectedIds.length === 0) return;
    commitSceneAction(`Dupliquer (${selectedIds.length})`, (draft) => {
      const newIds: string[] = [];
      for (const id of selectedIds) {
        const found = findObjectById(draft, id);
        if (!found) continue;
        const copy = cloneSubtreeWithFreshIds(
          found.obj,
          found.obj.prefabLink
            ? {
                prefabGuid: found.obj.prefabLink.prefabGuid,
                prefabName: found.obj.prefabLink.prefabName,
              }
            : undefined,
        );
        copy.name = `${found.obj.name} (copie)`;
        copy.transform.position[0] += 0.6;
        if (found.parent) found.parent.children.push(copy);
        else draft.objects.push(copy);
        newIds.push(copy.id);
      }
      return newIds.length > 0 ? newIds : selectedIds;
    });
  }, [selectedIds, commitSceneAction]);

  const handleGroupSelected = useCallback(() => {
    if (selectedIds.length === 0) return;
    commitSceneAction("Grouper la sélection", (draft) => {
      const selSet = new Set(selectedIds);
      const moved: GameObjectData[] = [];
      const extract = (list: GameObjectData[]): GameObjectData[] =>
        list.filter((item) => {
          if (selSet.has(item.id)) {
            moved.push(item);
            return false;
          }
          item.children = extract(item.children);
          return true;
        });
      draft.objects = extract(draft.objects);
      if (moved.length === 0) return selectedIds;
      const groupObj = createEditorObject("empty", 1);
      groupObj.name = `Groupe (${moved.length})`;
      groupObj.children = moved;
      draft.objects.push(groupObj);
      return [groupObj.id];
    });
    appendLog("info", "Hiérarchie", "Sélection regroupée.");
  }, [selectedIds, commitSceneAction, appendLog]);

  const handleToggleActive = useCallback(
    (id: string) => {
      commitSceneAction("Basculer visibilité", (draft) => {
        const found = findObjectById(draft, id);
        if (found) found.obj.active = !found.obj.active;
      });
    },
    [commitSceneAction],
  );

  const handleReparentToRoot = useCallback(
    (id: string) => {
      commitSceneAction("Détacher à la racine", (draft) => {
        const found = findObjectById(draft, id);
        if (!found || !found.parent) return;
        found.parent.children = found.parent.children.filter((c) => c.id !== id);
        draft.objects.push(found.obj);
      });
    },
    [commitSceneAction],
  );

  const handleMutateObject = useCallback(
    (mutator: (obj: GameObjectData) => void, rebuildScene = false, undoLabel = "Modifier propriété") => {
      if (!primarySelectedId) return;
      commitSceneAction(
        undoLabel,
        (draft) => {
          const found = findObjectById(draft, primarySelectedId);
          if (found) mutator(found.obj);
        },
        rebuildScene,
      );
    },
    [primarySelectedId, commitSceneAction],
  );

  const handleObjectTransformChanged = useCallback(
    (id: string, pos: Vec3, rot: Quat, scale: Vec3) => {
      const found = findObjectById(sceneRef.current, id);
      if (!found) return;
      found.obj.transform.position = pos;
      found.obj.transform.rotation = rot;
      found.obj.transform.scale = scale;
      setUiTick((t) => t + 1);
    },
    [],
  );

  const handleTransformDragCommitted = useCallback(
    (id: string, beforeTransform: TransformData, afterTransform: TransformData) => {
      const changed =
        JSON.stringify(beforeTransform) !== JSON.stringify(afterTransform);
      if (!changed) return;
      const afterScene = cloneScene(sceneRef.current);
      const beforeScene = cloneScene(sceneRef.current);
      const foundBefore = findObjectById(beforeScene, id);
      if (foundBefore) foundBefore.obj.transform = beforeTransform;
      const foundAfter = findObjectById(afterScene, id);
      if (foundAfter) foundAfter.obj.transform = afterTransform;
      undoHistoryRef.current.record(
        "Transformer l'objet",
        beforeScene,
        afterScene,
        selectedIds,
        selectedIds,
      );
      setUiTick((t) => t + 1);
    },
    [selectedIds],
  );

  // Prefabs CRUD
  const handleCreatePrefabFromSelected = useCallback(() => {
    if (!primaryObject) return;
    const doc = createPrefabFromObject(primaryObject);
    setPrefabs((prev) => ({ ...prev, [doc.guid]: doc }));
    const fileName = `${doc.name.replace(/\s+/g, "_")}.prefab.json`;
    setAssets((prev) => [
      {
        guid: doc.guid,
        name: fileName,
        path: `Assets/Prefabs/${fileName}`,
        folder: "Assets/Prefabs",
        kind: "prefab",
        sha256Short: pseudoSha256Short(JSON.stringify(doc)),
        sizeBytes: JSON.stringify(doc).length,
        favorite: false,
        dependencies: [],
      },
      ...prev,
    ]);
    commitSceneAction(`Créer Prefab ${doc.name}`, (draft) => {
      const found = findObjectById(draft, primaryObject.id);
      if (found) {
        found.obj.prefabLink = {
          prefabGuid: doc.guid,
          prefabName: doc.name,
          sourceNodeId: primaryObject.id,
        };
      }
    });
    appendLog("info", "Prefabs", `Prefab enregistré : ${fileName} (${doc.guid.slice(0, 8)})`);
  }, [primaryObject, commitSceneAction, appendLog]);

  const handleInstantiatePrefab = useCallback(
    (guid: string) => {
      const doc = prefabs[guid];
      if (!doc) {
        appendLog("error", "Prefabs", `Prefab introuvable : ${guid}`);
        return;
      }
      const instance = cloneSubtreeWithFreshIds(doc.root, {
        prefabGuid: doc.guid,
        prefabName: doc.name,
      });
      instance.transform.position = [
        instance.transform.position[0] + (Math.random() - 0.5) * 2.0,
        instance.transform.position[1],
        instance.transform.position[2] + (Math.random() - 0.5) * 2.0,
      ];
      commitSceneAction(`Instancier ${doc.name}`, (draft) => {
        draft.objects.push(instance);
        return [instance.id];
      });
      appendLog("info", "Prefabs", `Instance créée depuis ${doc.name}`);
    },
    [prefabs, commitSceneAction, appendLog],
  );

  const handleRevertPrefabInstance = useCallback(() => {
    if (!primaryObject || !linkedPrefab) return;
    commitSceneAction(`Rétablir ${linkedPrefab.name}`, (draft) => {
      const found = findObjectById(draft, primaryObject.id);
      if (!found) return;
      const keepPos: Vec3 = [...found.obj.transform.position];
      const fresh = cloneSubtreeWithFreshIds(linkedPrefab.root, {
        prefabGuid: linkedPrefab.guid,
        prefabName: linkedPrefab.name,
      });
      fresh.id = found.obj.id;
      fresh.transform.position = keepPos;
      if (found.parent) {
        found.parent.children = found.parent.children.map((c) => (c.id === fresh.id ? fresh : c));
      } else {
        draft.objects = draft.objects.map((o) => (o.id === fresh.id ? fresh : o));
      }
    });
    appendLog("info", "Prefabs", `Surcharges rétablies sur ${primaryObject.name}`);
  }, [primaryObject, linkedPrefab, commitSceneAction, appendLog]);

  const handleApplyPrefabInstance = useCallback(() => {
    if (!primaryObject || !linkedPrefab) return;
    const updated = applyOverridesToPrefab(primaryObject, linkedPrefab);
    setPrefabs((prev) => ({ ...prev, [updated.guid]: updated }));
    let propagated = 0;
    commitSceneAction(`Appliquer à ${updated.name}`, (draft) => {
      propagated = propagatePrefabToScene(draft, updated, primaryObject.id);
    });
    appendLog(
      "info",
      "Prefabs",
      `Modifications appliquées à ${updated.name} (${propagated} autre(s) instance(s) synchronisée(s)).`,
    );
  }, [primaryObject, linkedPrefab, commitSceneAction, appendLog]);

  const handleDeletePrefab = useCallback(
    (guid: string) => {
      setPrefabs((prev) => {
        const next = { ...prev };
        delete next[guid];
        return next;
      });
      setAssets((prev) => prev.filter((a) => a.guid !== guid));
      appendLog("warning", "Prefabs", `Prefab supprimé (${guid.slice(0, 8)}).`);
    },
    [appendLog],
  );

  // Playback Controls: Play FPS & Simulate in Editor
  const handleStartPlayMode = useCallback(() => {
    const player = iterSceneObjects(sceneRef.current).find(
      (o) => o.active && getComponent(o, "PlayerControllerComponent")?.enabled,
    );
    if (!player) {
      setPlayStatus("Ajoutez un contrôleur joueur à la scène avant de jouer.");
      appendLog("warning", "Runtime", "Impossible de lancer Play Mode : aucun contrôleur joueur.");
      return;
    }
    const rb = getComponent(player, "RigidBodyComponent");
    const col = getComponent(player, "BoxColliderComponent");
    if (!rb || !col) {
      setPlayStatus("Le joueur doit avoir un corps rigide et un collider boîte.");
      return;
    }
    preRuntimeSnapshotRef.current = cloneScene(sceneRef.current);
    physicsRef.current.enabled = true;
    setSimulationPaused(false);
    setSelectedIds([]);
    setPlayStatus("");
    setPlaybackMode("play");
    appendLog("info", "Runtime", "Mode Jeu FPS démarré (snapshot isolé).");
  }, [appendLog]);

  const handleStartSimulateMode = useCallback(() => {
    if (playbackMode !== "edit") return;
    preRuntimeSnapshotRef.current = cloneScene(sceneRef.current);
    physicsRef.current.enabled = true;
    setSimulationPaused(false);
    setPlayStatus("Simulation physique & IA active dans la vue éditeur.");
    setPlaybackMode("simulate");
    appendLog("info", "Runtime", "Mode Simulation démarré.");
  }, [playbackMode, appendLog]);

  const handleStopPlayback = useCallback(() => {
    setPlaybackMode("edit");
    setSimulationPaused(false);
    physicsRef.current.enabled = physicsEnabled;
    if (preRuntimeSnapshotRef.current) {
      sceneRef.current = preRuntimeSnapshotRef.current;
      preRuntimeSnapshotRef.current = null;
      setSceneRevision((r) => r + 1);
    }
    setPlayStatus("");
    appendLog("info", "Runtime", "Scène restaurée à son état d'édition exact.");
  }, [physicsEnabled, appendLog]);

  const handleRespawnDemo = useCallback(() => {
    if (preRuntimeSnapshotRef.current) {
      sceneRef.current = cloneScene(preRuntimeSnapshotRef.current);
      setSceneRevision((r) => r + 1);
      setPlaybackMode("edit");
      setTimeout(() => {
        physicsRef.current.enabled = true;
        setPlaybackMode("play");
      }, 20);
    }
  }, []);

  const handleSaveLocal = useCallback(() => {
    try {
      const json = SceneSerializer.toJSON(sceneRef.current);
      localStorage.setItem(LOCAL_STORAGE_KEY, json);
      undoHistoryRef.current.markSaved();
      setFileStatus("Sauvegardé dans le navigateur");
      setUiTick((t) => t + 1);
      appendLog("info", "Fichier", `Scène sauvegardée (${sceneRef.current.name}).`);
    } catch (err) {
      const msg = err instanceof Error ? err.message : String(err);
      setFileStatus(`Erreur : ${msg}`);
      appendLog("error", "Fichier", msg);
    }
  }, [appendLog]);

  const handleLoadLocal = useCallback(() => {
    try {
      const json = localStorage.getItem(LOCAL_STORAGE_KEY);
      if (!json) {
        setFileStatus("Aucune sauvegarde locale trouvée");
        appendLog("warning", "Fichier", "Aucune sauvegarde locale disponible.");
        return;
      }
      const loaded = SceneSerializer.fromJSON(json);
      sceneRef.current = loaded;
      newObjectIndexRef.current = iterSceneObjects(loaded).length;
      undoHistoryRef.current.reset();
      setSelectedIds([]);
      setSceneRevision((r) => r + 1);
      setFileStatus(`Chargé : ${loaded.name}`);
      appendLog("info", "Fichier", `Scène chargée : ${loaded.name}`);
    } catch (err) {
      const msg = err instanceof Error ? err.message : String(err);
      setFileStatus(`Erreur : ${msg}`);
      appendLog("error", "Fichier", msg);
    }
  }, [appendLog]);

  const handleExportJson = useCallback(() => {
    try {
      const json = SceneSerializer.toJSON(sceneRef.current);
      const blob = new Blob([json], { type: "application/json" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "ma_scene.json";
      a.click();
      URL.revokeObjectURL(url);
      setFileStatus("Exporté : ma_scene.json");
      appendLog("info", "Fichier", "Export JSON effectué (ma_scene.json).");
    } catch (err) {
      appendLog("error", "Fichier", String(err));
    }
  }, [appendLog]);

  const handleImportJson = useCallback(
    (text: string, filename: string) => {
      try {
        const loaded = SceneSerializer.fromJSON(text);
        sceneRef.current = loaded;
        newObjectIndexRef.current = iterSceneObjects(loaded).length;
        undoHistoryRef.current.reset();
        setSelectedIds([]);
        setSceneRevision((r) => r + 1);
        setFileStatus(`Chargé : ${filename}`);
        appendLog("info", "Fichier", `Importé : ${filename}`);
      } catch (err) {
        const msg = err instanceof Error ? err.message : String(err);
        setFileStatus(`Erreur JSON : ${msg}`);
        appendLog("error", "Fichier", `Échec import ${filename} : ${msg}`);
      }
    },
    [appendLog],
  );

  const applyTemplateSwitch = useCallback(
    (templateId: ProjectTemplateId) => {
      const nextScene = createProjectTemplateScene(templateId);
      sceneRef.current = nextScene;
      newObjectIndexRef.current = iterSceneObjects(nextScene).length;
      undoHistoryRef.current.reset();
      setSelectedIds([]);
      setSceneRevision((r) => r + 1);
      setFileStatus(`Modèle chargé : ${nextScene.name}`);
      const nextRecent = [
        { name: nextScene.name, template: templateId, updatedAt: formatTimeStamp() },
        ...recentProjects.filter((r) => r.name !== nextScene.name).slice(0, 5),
      ];
      setRecentProjects(nextRecent);
      try {
        localStorage.setItem(RECENT_STORAGE_KEY, JSON.stringify(nextRecent));
      } catch {
        // ignore
      }
      setProjectModalOpen(false);
      appendLog("info", "Projet", `Projet ouvert depuis le modèle "${nextScene.name}".`);
    },
    [recentProjects, appendLog],
  );

  const requestTemplateSwitch = useCallback(
    (templateId: ProjectTemplateId) => {
      if (undoHistoryRef.current.isDirty) {
        setPendingTemplateSwitch(templateId);
      } else {
        applyTemplateSwitch(templateId);
      }
    },
    [applyTemplateSwitch],
  );

  // Global keyboard shortcuts (Ctrl+Z, Ctrl+Y, Ctrl+S, Ctrl+D, Ctrl+G)
  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if (playbackMode !== "edit") return;
      const target = e.target as HTMLElement | null;
      if (target && (target.tagName === "INPUT" || target.tagName === "TEXTAREA")) return;

      if (e.ctrlKey || e.metaKey) {
        const code = e.code;
        if (code === "KeyZ" && !e.shiftKey) {
          e.preventDefault();
          handleUndo();
        } else if (code === "KeyY" || (code === "KeyZ" && e.shiftKey)) {
          e.preventDefault();
          handleRedo();
        } else if (code === "KeyS") {
          e.preventDefault();
          handleSaveLocal();
        } else if (code === "KeyD") {
          e.preventDefault();
          handleDuplicateSelected();
        } else if (code === "KeyG") {
          e.preventDefault();
          handleGroupSelected();
        }
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [
    playbackMode,
    handleUndo,
    handleRedo,
    handleSaveLocal,
    handleDuplicateSelected,
    handleGroupSelected,
  ]);

  const isDirty = undoHistoryRef.current.isDirty;

  return (
    <div className="w-screen h-screen flex flex-col overflow-hidden bg-[#0B0E14] text-[#E2E8F0]">
      {playbackMode !== "play" && (
        <header className="h-11 shrink-0 flex items-center justify-between gap-6 px-4 bg-[#10151F] border-b border-[#242D3D]">
          {/* Zone 1: Brand + Clean Unboxed Scene Title */}
          <div className="flex items-center gap-3 min-w-0">
            <span className="text-sm font-bold tracking-tight text-slate-100 whitespace-nowrap shrink-0">
              HORROR ENGINE
            </span>
            <span className="text-slate-600 text-xs" aria-hidden="true">
              /
            </span>
            <span className="text-xs font-medium text-slate-300 truncate max-w-52">
              {sceneRef.current.name}
              {isDirty ? " *" : ""}
            </span>
          </div>

          {/* Zone 2: Editor Actions */}
          <nav className="flex items-center gap-1.5 shrink-0">
            <button
              type="button"
              onClick={() => setProjectModalOpen(true)}
              className="flex items-center gap-1.5 px-2.5 py-1 rounded text-xs text-slate-200 hover:bg-[#182030] border border-transparent hover:border-[#242D3D] whitespace-nowrap"
            >
              <FolderKanban className="w-3.5 h-3.5 text-amber-400" />
              Projets
            </button>
            <button
              type="button"
              onClick={handleSaveLocal}
              className="flex items-center gap-1.5 px-2.5 py-1 rounded text-xs text-slate-200 hover:bg-[#182030] border border-transparent hover:border-[#242D3D] whitespace-nowrap"
            >
              <Save className="w-3.5 h-3.5" />
              Sauvegarder
            </button>
            <button
              type="button"
              disabled={!undoHistoryRef.current.canUndo || playbackMode !== "edit"}
              onClick={handleUndo}
              title={undoHistoryRef.current.undoLabel ? `Annuler : ${undoHistoryRef.current.undoLabel}` : "Annuler (Ctrl+Z)"}
              className="flex items-center gap-1 px-2 py-1 rounded text-xs text-slate-300 hover:bg-[#182030] disabled:opacity-35 whitespace-nowrap"
            >
              <Undo2 className="w-3.5 h-3.5" />
              Annuler
            </button>
            <button
              type="button"
              disabled={!undoHistoryRef.current.canRedo || playbackMode !== "edit"}
              onClick={handleRedo}
              title={undoHistoryRef.current.redoLabel ? `Rétablir : ${undoHistoryRef.current.redoLabel}` : "Rétablir (Ctrl+Y)"}
              className="flex items-center gap-1 px-2 py-1 rounded text-xs text-slate-300 hover:bg-[#182030] disabled:opacity-35 whitespace-nowrap"
            >
              <Redo2 className="w-3.5 h-3.5" />
              Rétablir
            </button>
            <button
              type="button"
              onClick={() => setKeymapModalOpen(true)}
              className="flex items-center gap-1.5 px-2.5 py-1 rounded text-xs text-slate-300 hover:bg-[#182030] whitespace-nowrap"
            >
              <Keyboard className="w-3.5 h-3.5" />
              Raccourcis
            </button>
          </nav>

          {/* Zone 3: Runtime Play / Simulate Controls */}
          <div className="flex items-center gap-2 shrink-0">
            {playStatus && (
              <span className="text-[11px] text-amber-300 max-w-48 truncate" title={playStatus}>
                {playStatus}
              </span>
            )}
            {playbackMode === "edit" ? (
              <>
                <button
                  type="button"
                  onClick={handleStartSimulateMode}
                  className="px-3 py-1 rounded text-xs font-medium bg-[#182030] hover:bg-[#222C40] border border-[#242D3D] text-slate-200 whitespace-nowrap"
                >
                  Simuler
                </button>
                <button
                  type="button"
                  onClick={handleStartPlayMode}
                  className="flex items-center gap-1.5 px-3.5 py-1 rounded text-xs font-semibold bg-amber-500 hover:bg-amber-400 text-[#0B0E14] whitespace-nowrap transition-colors"
                >
                  <Play className="w-3.5 h-3.5 fill-current" />
                  Jouer (FPS)
                </button>
              </>
            ) : (
              <>
                <button
                  type="button"
                  onClick={() => setSimulationPaused((p) => !p)}
                  className="flex items-center gap-1 px-2.5 py-1 rounded text-xs bg-[#182030] hover:bg-[#222C40] border border-[#242D3D] text-slate-200 whitespace-nowrap"
                >
                  <Pause className="w-3.5 h-3.5" />
                  {simulationPaused ? "Reprendre" : "Pause"}
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setSimulationPaused(true);
                    setStepTrigger((t) => t + 1);
                  }}
                  className="flex items-center gap-1 px-2.5 py-1 rounded text-xs bg-[#182030] hover:bg-[#222C40] border border-[#242D3D] text-slate-200 whitespace-nowrap"
                >
                  <SkipForward className="w-3.5 h-3.5" />
                  Pas +1
                </button>
                <button
                  type="button"
                  onClick={handleStopPlayback}
                  className="flex items-center gap-1.5 px-3 py-1 rounded text-xs font-semibold bg-red-900 hover:bg-red-800 border border-red-700 text-red-100 whitespace-nowrap"
                >
                  <Square className="w-3 h-3 fill-current" />
                  Arrêter
                </button>
              </>
            )}
          </div>
        </header>
      )}

      {/* Middle Studio Workspace */}
      <div className="flex-1 min-h-0 flex overflow-hidden">
        {playbackMode !== "play" && (
          <HierarchyPanel
            scene={sceneRef.current}
            selectedIds={selectedIds}
            fileStatus={fileStatus}
            collapsed={hierarchyCollapsed}
            onToggleCollapse={() => setHierarchyCollapsed((c) => !c)}
            onSelect={handleSelect}
            onCreateObject={handleCreateObject}
            onDeleteSelected={handleDeleteSelected}
            onDuplicateSelected={handleDuplicateSelected}
            onGroupSelected={handleGroupSelected}
            onToggleActive={handleToggleActive}
            onReparentToRoot={handleReparentToRoot}
            onSaveLocal={handleSaveLocal}
            onLoadLocal={handleLoadLocal}
            onExportJson={handleExportJson}
            onImportJson={handleImportJson}
            onResetDemo={() => requestTemplateSwitch("demo_complete")}
          />
        )}

        {/* Dominant Center Viewport Column */}
        <main className="flex-1 min-w-0 min-h-0 flex flex-col relative">
          {playbackMode !== "play" && (
            <div className="h-9 shrink-0 flex items-center justify-between px-3 bg-[#121722] border-b border-[#242D3D] text-[11px]">
              <div className="flex items-center gap-1">
                <span className="text-slate-400 mr-1">Affichage :</span>
                {(
                  [
                    ["lit", "Ombré PBR"],
                    ["wireframe", "Filaire"],
                    ["unlit", "Non-éclairé"],
                    ["colliders", "Colliders"],
                  ] as Array<[ViewportViewMode, string]>
                ).map(([vm, label]) => (
                  <button
                    key={vm}
                    type="button"
                    onClick={() => setViewMode(vm)}
                    className={`px-2 py-0.5 rounded border whitespace-nowrap ${
                      viewMode === vm
                        ? "bg-amber-500/15 border-amber-500/40 text-amber-200"
                        : "bg-[#151B26] border-[#242D3D] text-slate-400 hover:text-slate-200"
                    }`}
                  >
                    {label}
                  </button>
                ))}
              </div>

              <div className="flex items-center gap-1.5">
                <Camera className="w-3.5 h-3.5 text-slate-400" />
                {(
                  [
                    ["perspective", "Persp"],
                    ["top", "Haut"],
                    ["front", "Face"],
                    ["right", "Droite"],
                  ] as Array<[CameraPreset, string]>
                ).map(([preset, label]) => (
                  <button
                    key={preset}
                    type="button"
                    onClick={() => {
                      setCameraPreset(preset);
                      setCameraPresetTick((t) => t + 1);
                    }}
                    className={`px-2 py-0.5 rounded border whitespace-nowrap ${
                      cameraPreset === preset
                        ? "bg-[#1F293B] border-slate-600 text-slate-100"
                        : "bg-[#151B26] border-[#242D3D] text-slate-400 hover:text-slate-200"
                    }`}
                  >
                    {label}
                  </button>
                ))}
                <button
                  type="button"
                  onClick={() => setFocusTrigger((t) => t + 1)}
                  className="ml-1 px-2 py-0.5 rounded bg-[#182030] hover:bg-[#222C40] border border-[#242D3D] text-slate-200 whitespace-nowrap"
                  title="Cadrer l'objet sélectionné (F)"
                >
                  Cadrer (F)
                </button>
              </div>
            </div>
          )}

          <div className="flex-1 min-h-0 relative">
            <Viewport3D
              scene={sceneRef.current}
              sceneRevision={sceneRevision}
              selectedIds={selectedIds}
              primarySelectedId={primarySelectedId}
              settings={settings}
              playbackMode={playbackMode}
              simulationPaused={simulationPaused}
              stepTrigger={stepTrigger}
              viewMode={viewMode}
              cameraPreset={cameraPreset}
              cameraPresetTick={cameraPresetTick}
              focusTrigger={focusTrigger}
              physics={physicsRef.current}
              aiSystem={aiRef.current}
              audioEngine={audioRef.current}
              customPanoramaUrl={customPanoramaUrl}
              onSelect={handleSelect}
              onObjectTransformChanged={handleObjectTransformChanged}
              onTransformDragCommitted={handleTransformDragCommitted}
              onSceneTickSync={() => setUiTick((t) => t + 1)}
              onHudUpdate={setHud}
              onMetricsUpdate={setMetrics}
              onExitPlayMode={handleStopPlayback}
              onDeleteSelected={handleDeleteSelected}
              onChangeMode={(mode) => setSettings((s) => ({ ...s, mode }))}
              onChangeAxis={(axis) => setSettings((s) => ({ ...s, axis }))}
            />

            {playbackMode === "play" && (
              <PlayHud
                hud={hud}
                onStopPlay={handleStopPlayback}
                onRespawnDemo={handleRespawnDemo}
              />
            )}
          </div>
        </main>

        {playbackMode !== "play" && (
          <InspectorPanel
            selectedObject={primaryObject}
            selectedCount={selectedIds.length}
            collapsed={inspectorCollapsed}
            linkedPrefab={linkedPrefab}
            prefabOverrides={prefabOverrides}
            onToggleCollapse={() => setInspectorCollapsed((c) => !c)}
            onMutateObject={handleMutateObject}
            onCreatePrefabFromSelected={handleCreatePrefabFromSelected}
            onRevertPrefabInstance={handleRevertPrefabInstance}
            onApplyPrefabInstance={handleApplyPrefabInstance}
          />
        )}
      </div>

      {playbackMode !== "play" && (
        <PhaseCBottomDock
          activeTab={bottomDockTab}
          onChangeTab={setBottomDockTab}
          collapsed={bottomDockCollapsed}
          onToggleCollapse={() => setBottomDockCollapsed((c) => !c)}
          assets={assets}
          prefabs={prefabs}
          onInstantiatePrefab={handleInstantiatePrefab}
          onDeletePrefab={handleDeletePrefab}
          onToggleAssetFavorite={(guid) =>
            setAssets((prev) =>
              prev.map((a) => (a.guid === guid ? { ...a, favorite: !a.favorite } : a)),
            )
          }
          onCreateFolderAsset={(name) => {
            const clean = name.replace(/[^\w\- ]+/g, "_");
            setAssets((prev) => [
              {
                guid: generateId(),
                name: clean,
                path: `Assets/${clean}`,
                folder: "Assets",
                kind: "folder",
                sha256Short: pseudoSha256Short(clean),
                sizeBytes: 0,
                favorite: false,
                dependencies: [],
              },
              ...prev,
            ]);
            appendLog("info", "Assets", `Dossier créé : Assets/${clean}`);
          }}
          logs={logs}
          onClearLogs={() => setLogs([])}
          settings={settings}
          physicsEnabled={physicsEnabled}
          physicsGravity={physicsGravity}
          physicsContacts={physicsRef.current.lastStepContacts}
          audioMaster={audioMaster}
          audioSfx={audioSfx}
          audioAmbiance={audioAmbiance}
          audioMusic={audioMusic}
          musicPlaying={musicPlaying}
          onUpdateSettings={(patch) => setSettings((s) => ({ ...s, ...patch }))}
          onUploadPanorama={(url, name) => {
            if (customPanoramaUrl) URL.revokeObjectURL(customPanoramaUrl);
            setCustomPanoramaUrl(url);
            setSettings((s) => ({
              ...s,
              environmentPath: name,
              environmentStatus: `Panorama chargé : ${name}`,
            }));
          }}
          onTogglePhysics={(enabled) => {
            setPhysicsEnabled(enabled);
            physicsRef.current.enabled = enabled;
          }}
          onChangeGravity={(g) => {
            setPhysicsGravity(g);
            physicsRef.current.gravity = g;
          }}
          onAudioMaster={(v) => {
            setAudioMaster(v);
            audioRef.current.setMasterVolume(v);
          }}
          onAudioSfx={(v) => {
            setAudioSfx(v);
            audioRef.current.setSfxVolume(v);
          }}
          onAudioAmbiance={(v) => {
            setAudioAmbiance(v);
            audioRef.current.setAmbianceVolume(v);
          }}
          onAudioMusic={(v) => {
            setAudioMusic(v);
            audioRef.current.setMusicVolume(v);
          }}
          onToggleMusic={() => {
            if (audioRef.current.musicPlaying) {
              audioRef.current.stopMusic();
              setMusicPlaying(false);
            } else {
              audioRef.current.startMusic();
              setMusicPlaying(true);
            }
          }}
          metrics={metrics}
          objectCount={sceneStats.total}
          meshCount={sceneStats.meshes}
          lightCount={sceneStats.lights}
          colliderCount={sceneStats.colliders}
          playbackMode={playbackMode}
          undoDepth={undoHistoryRef.current.undoDepth}
          redoDepth={undoHistoryRef.current.redoDepth}
        />
      )}

      <ProjectManagerModal
        open={projectModalOpen}
        currentSceneName={sceneRef.current.name}
        recentProjects={recentProjects}
        onClose={() => setProjectModalOpen(false)}
        onSelectTemplate={requestTemplateSwitch}
        onLoadLocalScene={handleLoadLocal}
      />

      <KeymapModal
        open={keymapModalOpen}
        shortcuts={shortcuts}
        onClose={() => setKeymapModalOpen(false)}
        onUpdateBinding={(action, binding) => {
          const next = shortcuts.map((s) => (s.action === action ? { ...s, binding } : s));
          setShortcuts(next);
          try {
            localStorage.setItem(KEYMAP_STORAGE_KEY, JSON.stringify(next));
          } catch {
            // ignore
          }
        }}
        onResetDefaults={() => {
          setShortcuts(DEFAULT_KEYMAP);
          try {
            localStorage.setItem(KEYMAP_STORAGE_KEY, JSON.stringify(DEFAULT_KEYMAP));
          } catch {
            // ignore
          }
        }}
      />

      <UnsavedChangesModal
        open={pendingTemplateSwitch !== null}
        sceneName={sceneRef.current.name}
        onSaveAndContinue={() => {
          const tpl = pendingTemplateSwitch;
          setPendingTemplateSwitch(null);
          handleSaveLocal();
          if (tpl) applyTemplateSwitch(tpl);
        }}
        onDiscardAndContinue={() => {
          const tpl = pendingTemplateSwitch;
          setPendingTemplateSwitch(null);
          if (tpl) applyTemplateSwitch(tpl);
        }}
        onCancel={() => setPendingTemplateSwitch(null)}
      />
    </div>
  );
};

export default App;
