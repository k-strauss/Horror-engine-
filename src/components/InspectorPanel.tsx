import React from "react";
import {
  AudioBus,
  EngineComponent,
  GameObjectData,
  getComponent,
  Quat,
  quatNormalize,
  Vec3,
} from "../engine/types";
import { interactWithObject } from "../engine/gameplay";

import { PrefabDocument, PrefabOverrideSummary } from "../engine/editorPhaseC";

interface InspectorPanelProps {
  selectedObject: GameObjectData | null;
  selectedCount: number;
  collapsed: boolean;
  linkedPrefab: PrefabDocument | null;
  prefabOverrides: PrefabOverrideSummary[];
  onToggleCollapse: () => void;
  onMutateObject: (mutator: (obj: GameObjectData) => void, rebuildScene?: boolean, undoLabel?: string) => void;
  onCreatePrefabFromSelected: () => void;
  onRevertPrefabInstance: () => void;
  onApplyPrefabInstance: () => void;
}

function rgbToHex(c: Vec3): string {
  const clamp = (v: number) => Math.max(0, Math.min(255, Math.round(v * 255)));
  return (
    "#" +
    [clamp(c[0]), clamp(c[1]), clamp(c[2])]
      .map((n) => n.toString(16).padStart(2, "0"))
      .join("")
  );
}

function hexToRgb(hex: string): Vec3 {
  const clean = hex.replace("#", "");
  if (clean.length !== 6) return [0.72, 0.76, 0.82];
  return [
    parseInt(clean.slice(0, 2), 16) / 255,
    parseInt(clean.slice(2, 4), 16) / 255,
    parseInt(clean.slice(4, 6), 16) / 255,
  ];
}

const NumInput: React.FC<{
  value: number;
  step?: number;
  min?: number;
  max?: number;
  onChange: (v: number) => void;
}> = ({ value, step = 0.1, min, max, onChange }) => (
  <input
    type="number"
    step={step}
    min={min}
    max={max}
    value={Number.isFinite(value) ? Number(value.toFixed(3)) : 0}
    onChange={(e) => {
      const parsed = parseFloat(e.target.value);
      if (!Number.isFinite(parsed)) return;
      let clamped = parsed;
      if (min !== undefined) clamped = Math.max(min, clamped);
      if (max !== undefined) clamped = Math.min(max, clamped);
      onChange(clamped);
    }}
    className="w-full px-1.5 py-0.5 text-[11px] font-mono rounded bg-[#0B0E14] border border-[#242D3D] text-slate-200 focus:outline-none focus:border-amber-500"
  />
);

const Vec3Row: React.FC<{
  label: string;
  value: Vec3;
  step?: number;
  min?: number;
  onChange: (v: Vec3) => void;
}> = ({ label, value, step = 0.1, min, onChange }) => (
  <div className="space-y-1">
    <div className="text-[11px] text-slate-400">{label}</div>
    <div className="grid grid-cols-3 gap-1">
      {[0, 1, 2].map((i) => (
        <NumInput
          key={i}
          value={value[i]}
          step={step}
          min={min}
          onChange={(v) => {
            const next: Vec3 = [...value];
            next[i] = v;
            onChange(next);
          }}
        />
      ))}
    </div>
  </div>
);

export const InspectorPanel: React.FC<InspectorPanelProps> = ({
  selectedObject,
  selectedCount,
  collapsed,
  linkedPrefab,
  prefabOverrides,
  onToggleCollapse,
  onMutateObject,
  onCreatePrefabFromSelected,
  onRevertPrefabInstance,
  onApplyPrefabInstance,
}) => {
  if (collapsed) {
    return (
      <div className="w-9 shrink-0 h-full bg-[#10151F] border-l border-[#242D3D] flex flex-col items-center py-2">
        <button
          type="button"
          onClick={onToggleCollapse}
          className="px-1.5 py-2 text-[11px] font-medium text-slate-300 hover:text-amber-300"
          title="Déplier l'inspecteur"
        >
          ◂
        </button>
      </div>
    );
  }

  const removeComp = (type: EngineComponent["type"]) => {
    onMutateObject((obj) => {
      obj.components = obj.components.filter((c) => c.type !== type);
    }, true, `Retirer ${type}`);
  };

  const meshComp = selectedObject ? getComponent(selectedObject, "MeshComponent") : undefined;
  const ptLight = selectedObject ? getComponent(selectedObject, "PointLightComponent") : undefined;
  const dirLight = selectedObject ? getComponent(selectedObject, "DirectionalLightComponent") : undefined;
  const audioSrc = selectedObject ? getComponent(selectedObject, "AudioSourceComponent") : undefined;
  const collider = selectedObject ? getComponent(selectedObject, "BoxColliderComponent") : undefined;
  const rb = selectedObject ? getComponent(selectedObject, "RigidBodyComponent") : undefined;
  const player = selectedObject ? getComponent(selectedObject, "PlayerControllerComponent") : undefined;
  const interactable = selectedObject ? getComponent(selectedObject, "InteractableComponent") : undefined;
  const monsterAI = selectedObject ? getComponent(selectedObject, "MonsterAIComponent") : undefined;
  const health = selectedObject ? getComponent(selectedObject, "HealthComponent") : undefined;
  const inventory = selectedObject ? getComponent(selectedObject, "InventoryComponent") : undefined;
  const pickup = selectedObject ? getComponent(selectedObject, "ItemPickupComponent") : undefined;
  const locked = selectedObject ? getComponent(selectedObject, "LockedDoorComponent") : undefined;

  return (
    <aside className="w-80 shrink-0 h-full flex flex-col bg-[#10151F] border-l border-[#242D3D] overflow-hidden">
      <div className="flex items-center justify-between px-3 py-2 bg-[#151B26] border-b border-[#242D3D]">
        <span className="text-xs font-semibold tracking-wide text-slate-200">
          Inspecteur
        </span>
        <button
          type="button"
          onClick={onToggleCollapse}
          className="px-1.5 py-0.5 rounded text-[11px] text-slate-400 hover:text-white hover:bg-[#1E2636]"
          title="Réduire l'inspecteur"
        >
          ▸
        </button>
      </div>

      {!selectedObject ? (
        <div className="p-4 text-xs text-slate-400 space-y-2">
          <div className="text-slate-200 font-medium">Aucun objet sélectionné</div>
          <p>Sélectionnez un objet dans la hiérarchie ou cliquez directement dans la scène 3D.</p>
        </div>
      ) : (
        <div className="flex-1 overflow-y-auto p-3 space-y-3 text-xs">
          {selectedCount > 1 && (
            <div className="px-2.5 py-1.5 rounded bg-amber-500/10 border border-amber-500/35 text-[11px] text-amber-200">
              {selectedCount} objets sélectionnés · édition de la cible principale
            </div>
          )}

          {/* Prefab instance bar or Create Prefab */}
          <div className="p-2 rounded bg-[#151B26] border border-[#242D3D] space-y-1.5">
            {selectedObject.prefabLink ? (
              <>
                <div className="flex items-center justify-between text-[11px]">
                  <span className="text-sky-300 font-medium truncate">
                    Prefab : {selectedObject.prefabLink.prefabName}
                  </span>
                  <span className="font-mono text-[10px] text-slate-400 shrink-0 ml-2">
                    {prefabOverrides.length} surcharge(s)
                  </span>
                </div>
                {!linkedPrefab ? (
                  <div className="text-[11px] text-amber-300">
                    Référence GUID manquante : {selectedObject.prefabLink.prefabGuid.slice(0, 8)}
                  </div>
                ) : (
                  <div className="grid grid-cols-2 gap-1.5">
                    <button
                      type="button"
                      disabled={prefabOverrides.length === 0}
                      onClick={onRevertPrefabInstance}
                      className="px-2 py-1 text-[11px] rounded bg-[#10151F] hover:bg-[#1D2535] disabled:opacity-40 text-slate-200 border border-[#242D3D]"
                    >
                      Rétablir (Revert)
                    </button>
                    <button
                      type="button"
                      disabled={prefabOverrides.length === 0}
                      onClick={onApplyPrefabInstance}
                      className="px-2 py-1 text-[11px] rounded bg-amber-500/20 hover:bg-amber-500/30 disabled:opacity-40 text-amber-200 border border-amber-500/40"
                    >
                      Appliquer (Apply)
                    </button>
                  </div>
                )}
              </>
            ) : (
              <button
                type="button"
                onClick={onCreatePrefabFromSelected}
                className="w-full px-2 py-1 text-[11px] rounded bg-[#182030] hover:bg-[#222C40] text-slate-200 border border-[#242D3D]"
              >
                + Convertir en Prefab (.prefab.json)
              </button>
            )}
          </div>

          {/* Basic identity */}
          <div className="space-y-2">
            <div className="flex items-center gap-2">
              <input
                type="text"
                value={selectedObject.name}
                onChange={(e) => {
                  const val = e.target.value;
                  onMutateObject((obj) => {
                    obj.name = val;
                  }, false, "Renommer l'objet");
                }}
                className="flex-1 px-2 py-1 text-xs rounded bg-[#0B0E14] border border-[#242D3D] text-slate-100 focus:outline-none focus:border-amber-500"
              />
              <label className="flex items-center gap-1 text-[11px] text-slate-300 cursor-pointer shrink-0">
                <input
                  type="checkbox"
                  checked={selectedObject.active}
                  onChange={(e) => {
                    const checked = e.target.checked;
                    onMutateObject((obj) => {
                      obj.active = checked;
                    }, true, checked ? "Activer l'objet" : "Désactiver l'objet");
                  }}
                />
                Actif
              </label>
            </div>
          </div>

          {/* Transform */}
          <Section title="Transformation">
            <Vec3Row
              label="Position"
              value={selectedObject.transform.position}
              onChange={(v) =>
                onMutateObject((obj) => {
                  obj.transform.position = v;
                }, false)
              }
            />
            <Vec3Row
              label="Échelle"
              value={selectedObject.transform.scale}
              min={0.01}
              onChange={(v) =>
                onMutateObject((obj) => {
                  obj.transform.scale = [Math.max(0.01, v[0]), Math.max(0.01, v[1]), Math.max(0.01, v[2])];
                }, false)
              }
            />
            <div className="space-y-1">
              <div className="text-[11px] text-slate-400">Rotation quaternion (X, Y, Z, W)</div>
              <div className="grid grid-cols-4 gap-1">
                {[0, 1, 2, 3].map((i) => (
                  <NumInput
                    key={i}
                    value={selectedObject.transform.rotation[i]}
                    step={0.05}
                    onChange={(v) =>
                      onMutateObject((obj) => {
                        const q: Quat = [...obj.transform.rotation];
                        q[i] = v;
                        obj.transform.rotation = quatNormalize(q);
                      }, false)
                    }
                  />
                ))}
              </div>
            </div>
          </Section>

          {/* Material */}
          {meshComp && (
            <Section title="Matériau PBR">
              <div className="flex items-center justify-between gap-2">
                <span className="text-[11px] text-slate-400">Couleur RGB</span>
                <input
                  type="color"
                  value={rgbToHex(meshComp.material.baseColor)}
                  onChange={(e) => {
                    const rgb = hexToRgb(e.target.value);
                    onMutateObject((obj) => {
                      const m = getComponent(obj, "MeshComponent");
                      if (m) m.material.baseColor = rgb;
                    }, true);
                  }}
                  className="w-8 h-5 rounded cursor-pointer bg-transparent border border-slate-700"
                />
              </div>
              <SliderRow
                label="Métallique"
                value={meshComp.material.metallic}
                min={0}
                max={1}
                step={0.02}
                onChange={(v) =>
                  onMutateObject((obj) => {
                    const m = getComponent(obj, "MeshComponent");
                    if (m) m.material.metallic = v;
                  }, true)
                }
              />
              <SliderRow
                label="Rugosité"
                value={meshComp.material.roughness}
                min={0.04}
                max={1}
                step={0.02}
                onChange={(v) =>
                  onMutateObject((obj) => {
                    const m = getComponent(obj, "MeshComponent");
                    if (m) m.material.roughness = v;
                  }, true)
                }
              />
              <Vec3Row
                label="Émission RGB"
                value={meshComp.material.emissive}
                min={0}
                onChange={(v) =>
                  onMutateObject((obj) => {
                    const m = getComponent(obj, "MeshComponent");
                    if (m) m.material.emissive = v;
                  }, true)
                }
              />
              <div className="space-y-1">
                <div className="text-[11px] text-slate-400">Texture albedo (procédurale)</div>
                <input
                  type="text"
                  placeholder="ex: beton, bois, porte"
                  value={meshComp.material.texturePath ?? ""}
                  onChange={(e) => {
                    const val = e.target.value.trim() || null;
                    onMutateObject((obj) => {
                      const m = getComponent(obj, "MeshComponent");
                      if (m) m.material.texturePath = val;
                    }, true);
                  }}
                  className="w-full px-2 py-1 text-[11px] rounded bg-slate-900 border border-slate-700 text-slate-200"
                />
              </div>
              <div className="grid grid-cols-2 gap-1.5 items-center">
                <span className="text-[11px] text-slate-400">Répétition UV</span>
                <div className="grid grid-cols-2 gap-1">
                  {[0, 1].map((i) => (
                    <NumInput
                      key={i}
                      value={meshComp.material.uvTiling[i]}
                      min={0.1}
                      step={0.5}
                      onChange={(v) =>
                        onMutateObject((obj) => {
                          const m = getComponent(obj, "MeshComponent");
                          if (m) {
                            const next: [number, number] = [...m.material.uvTiling];
                            next[i] = Math.max(0.05, v);
                            m.material.uvTiling = next;
                          }
                        }, true)
                      }
                    />
                  ))}
                </div>
              </div>
            </Section>
          )}

          {/* Point Light */}
          {ptLight && (
            <Section title="Lumière ponctuelle">
              <div className="flex items-center justify-between">
                <span className="text-[11px] text-slate-400">Couleur</span>
                <input
                  type="color"
                  value={rgbToHex(ptLight.color)}
                  onChange={(e) => {
                    const rgb = hexToRgb(e.target.value);
                    onMutateObject((obj) => {
                      const l = getComponent(obj, "PointLightComponent");
                      if (l) l.color = rgb;
                    }, true);
                  }}
                  className="w-8 h-5 rounded cursor-pointer bg-transparent border border-slate-700"
                />
              </div>
              <SliderRow
                label="Intensité"
                value={ptLight.intensity}
                min={0}
                max={40}
                step={0.5}
                onChange={(v) =>
                  onMutateObject((obj) => {
                    const l = getComponent(obj, "PointLightComponent");
                    if (l) l.intensity = v;
                  }, true)
                }
              />
              <SliderRow
                label="Portée"
                value={ptLight.range}
                min={0.5}
                max={60}
                step={0.5}
                onChange={(v) =>
                  onMutateObject((obj) => {
                    const l = getComponent(obj, "PointLightComponent");
                    if (l) l.range = v;
                  }, true)
                }
              />
            </Section>
          )}

          {/* Directional Light */}
          {dirLight && (
            <Section title="Lumière directionnelle">
              <Vec3Row
                label="Direction"
                value={dirLight.direction}
                step={0.05}
                onChange={(v) =>
                  onMutateObject((obj) => {
                    const l = getComponent(obj, "DirectionalLightComponent");
                    if (l) l.direction = v;
                  }, true)
                }
              />
              <SliderRow
                label="Intensité"
                value={dirLight.intensity}
                min={0}
                max={10}
                step={0.1}
                onChange={(v) =>
                  onMutateObject((obj) => {
                    const l = getComponent(obj, "DirectionalLightComponent");
                    if (l) l.intensity = v;
                  }, true)
                }
              />
            </Section>
          )}

          {/* Audio Source */}
          <Section title="Source audio 3D">
            {!audioSrc ? (
              <AddButton
                label="Ajouter une source audio"
                onClick={() =>
                  onMutateObject((obj) => {
                    obj.components.push({
                      type: "AudioSourceComponent",
                      enabled: true,
                      soundPath: "procedural://ambiance",
                      volume: 0.7,
                      loop: true,
                      spatial: true,
                      minDistance: 1.0,
                      maxDistance: 18.0,
                      bus: "SFX",
                      echoAmount: 0.2,
                      echoDelayMs: 180,
                    });
                  }, false)
                }
              />
            ) : (
              <div className="space-y-2">
                <CheckboxRow
                  label="Audio actif"
                  checked={audioSrc.enabled}
                  onChange={(c) =>
                    onMutateObject((obj) => {
                      const a = getComponent(obj, "AudioSourceComponent");
                      if (a) a.enabled = c;
                    }, false)
                  }
                />
                <SliderRow
                  label="Volume source"
                  value={audioSrc.volume}
                  min={0}
                  max={1}
                  step={0.05}
                  onChange={(v) =>
                    onMutateObject((obj) => {
                      const a = getComponent(obj, "AudioSourceComponent");
                      if (a) a.volume = v;
                    }, false)
                  }
                />
                <div className="flex items-center gap-3">
                  <CheckboxRow
                    label="Boucle"
                    checked={audioSrc.loop}
                    onChange={(c) =>
                      onMutateObject((obj) => {
                        const a = getComponent(obj, "AudioSourceComponent");
                        if (a) a.loop = c;
                      }, false)
                    }
                  />
                  <CheckboxRow
                    label="Spatial 3D"
                    checked={audioSrc.spatial}
                    onChange={(c) =>
                      onMutateObject((obj) => {
                        const a = getComponent(obj, "AudioSourceComponent");
                        if (a) a.spatial = c;
                      }, false)
                    }
                  />
                </div>
                <div className="flex items-center gap-2 text-[11px]">
                  <span className="text-slate-400">Bus :</span>
                  {(["SFX", "AMBIANCE"] as AudioBus[]).map((bus) => (
                    <button
                      key={bus}
                      type="button"
                      onClick={() =>
                        onMutateObject((obj) => {
                          const a = getComponent(obj, "AudioSourceComponent");
                          if (a) a.bus = bus;
                        }, false)
                      }
                      className={`px-2 py-0.5 rounded border ${
                        audioSrc.bus === bus
                          ? "bg-amber-500/20 border-amber-500/60 text-amber-200"
                          : "bg-slate-800 border-slate-700 text-slate-400"
                      }`}
                    >
                      {bus}
                    </button>
                  ))}
                </div>
                <SliderRow
                  label="Écho"
                  value={audioSrc.echoAmount}
                  min={0}
                  max={0.8}
                  step={0.05}
                  onChange={(v) =>
                    onMutateObject((obj) => {
                      const a = getComponent(obj, "AudioSourceComponent");
                      if (a) a.echoAmount = v;
                    }, false)
                  }
                />
                <RemoveButton label="Retirer la source audio" onClick={() => removeComp("AudioSourceComponent")} />
              </div>
            )}
          </Section>

          {/* Collision */}
          <Section title="Collision">
            {!collider ? (
              <AddButton
                label="Ajouter un collider boîte"
                onClick={() =>
                  onMutateObject((obj) => {
                    obj.components.push({
                      type: "BoxColliderComponent",
                      enabled: true,
                      size: [1, 1, 1],
                      offset: [0, 0, 0],
                      isTrigger: false,
                    });
                  }, false)
                }
              />
            ) : (
              <div className="space-y-2">
                <CheckboxRow
                  label="Collider actif"
                  checked={collider.enabled}
                  onChange={(c) =>
                    onMutateObject((obj) => {
                      const col = getComponent(obj, "BoxColliderComponent");
                      if (col) col.enabled = c;
                    }, false)
                  }
                />
                <Vec3Row
                  label="Taille collider"
                  value={collider.size}
                  min={0.05}
                  onChange={(v) =>
                    onMutateObject((obj) => {
                      const col = getComponent(obj, "BoxColliderComponent");
                      if (col) col.size = v;
                    }, false)
                  }
                />
                <Vec3Row
                  label="Décalage"
                  value={collider.offset}
                  onChange={(v) =>
                    onMutateObject((obj) => {
                      const col = getComponent(obj, "BoxColliderComponent");
                      if (col) col.offset = v;
                    }, false)
                  }
                />
                <CheckboxRow
                  label="Déclencheur (trigger)"
                  checked={collider.isTrigger}
                  onChange={(c) =>
                    onMutateObject((obj) => {
                      const col = getComponent(obj, "BoxColliderComponent");
                      if (col) col.isTrigger = c;
                    }, false)
                  }
                />
                <RemoveButton label="Retirer le collider" onClick={() => removeComp("BoxColliderComponent")} />
              </div>
            )}
          </Section>

          {/* RigidBody */}
          <Section title="Corps rigide">
            {!rb ? (
              <AddButton
                label="Ajouter un corps rigide"
                onClick={() =>
                  onMutateObject((obj) => {
                    obj.components.push({
                      type: "RigidBodyComponent",
                      enabled: true,
                      mass: 1.0,
                      useGravity: true,
                      isKinematic: false,
                      restitution: 0.05,
                      friction: 0.6,
                      linearDamping: 0.02,
                      velocity: [0, 0, 0],
                    });
                    if (!getComponent(obj, "BoxColliderComponent")) {
                      obj.components.push({
                        type: "BoxColliderComponent",
                        enabled: true,
                        size: [1, 1, 1],
                        offset: [0, 0, 0],
                        isTrigger: false,
                      });
                    }
                  }, false)
                }
              />
            ) : (
              <div className="space-y-2">
                <CheckboxRow
                  label="Corps rigide actif"
                  checked={rb.enabled}
                  onChange={(c) =>
                    onMutateObject((obj) => {
                      const r = getComponent(obj, "RigidBodyComponent");
                      if (r) r.enabled = c;
                    }, false)
                  }
                />
                <div className="grid grid-cols-2 gap-2 items-center">
                  <span className="text-[11px] text-slate-400">Masse (kg)</span>
                  <NumInput
                    value={rb.mass}
                    min={0.1}
                    onChange={(v) =>
                      onMutateObject((obj) => {
                        const r = getComponent(obj, "RigidBodyComponent");
                        if (r) r.mass = v;
                      }, false)
                    }
                  />
                </div>
                <div className="flex items-center gap-3">
                  <CheckboxRow
                    label="Gravité"
                    checked={rb.useGravity}
                    onChange={(c) =>
                      onMutateObject((obj) => {
                        const r = getComponent(obj, "RigidBodyComponent");
                        if (r) r.useGravity = c;
                      }, false)
                    }
                  />
                  <CheckboxRow
                    label="Cinématique"
                    checked={rb.isKinematic}
                    onChange={(c) =>
                      onMutateObject((obj) => {
                        const r = getComponent(obj, "RigidBodyComponent");
                        if (r) r.isKinematic = c;
                      }, false)
                    }
                  />
                </div>
                <SliderRow
                  label="Rebond"
                  value={rb.restitution}
                  min={0}
                  max={1}
                  step={0.05}
                  onChange={(v) =>
                    onMutateObject((obj) => {
                      const r = getComponent(obj, "RigidBodyComponent");
                      if (r) r.restitution = v;
                    }, false)
                  }
                />
                <SliderRow
                  label="Frottement"
                  value={rb.friction}
                  min={0}
                  max={1}
                  step={0.05}
                  onChange={(v) =>
                    onMutateObject((obj) => {
                      const r = getComponent(obj, "RigidBodyComponent");
                      if (r) r.friction = v;
                    }, false)
                  }
                />
                <RemoveButton label="Retirer le corps rigide" onClick={() => removeComp("RigidBodyComponent")} />
              </div>
            )}
          </Section>

          {/* Player Controller */}
          <Section title="Contrôleur joueur FPS">
            {!player ? (
              <AddButton
                label="Ajouter un contrôleur joueur"
                onClick={() =>
                  onMutateObject((obj) => {
                    obj.components.push({
                      type: "PlayerControllerComponent",
                      enabled: true,
                      walkSpeed: 4.5,
                      sprintMultiplier: 1.65,
                      jumpSpeed: 5.0,
                      eyeHeight: 0.68,
                      mouseSensitivity: 0.0025,
                      fieldOfView: 75.0,
                      interactionDistance: 2.8,
                    });
                    if (!getComponent(obj, "BoxColliderComponent")) {
                      obj.components.push({
                        type: "BoxColliderComponent",
                        enabled: true,
                        size: [0.6, 1.8, 0.6],
                        offset: [0, 0, 0],
                        isTrigger: false,
                      });
                    }
                    if (!getComponent(obj, "RigidBodyComponent")) {
                      obj.components.push({
                        type: "RigidBodyComponent",
                        enabled: true,
                        mass: 70,
                        useGravity: true,
                        isKinematic: false,
                        restitution: 0,
                        friction: 0.85,
                        linearDamping: 0,
                        velocity: [0, 0, 0],
                      });
                    }
                  }, false)
                }
              />
            ) : (
              <div className="space-y-2">
                <CheckboxRow
                  label="Contrôleur actif"
                  checked={player.enabled}
                  onChange={(c) =>
                    onMutateObject((obj) => {
                      const p = getComponent(obj, "PlayerControllerComponent");
                      if (p) p.enabled = c;
                    }, false)
                  }
                />
                <SliderRow
                  label="Vitesse marche"
                  value={player.walkSpeed}
                  min={0.5}
                  max={20}
                  step={0.5}
                  onChange={(v) =>
                    onMutateObject((obj) => {
                      const p = getComponent(obj, "PlayerControllerComponent");
                      if (p) p.walkSpeed = v;
                    }, false)
                  }
                />
                <SliderRow
                  label="Champ de vision"
                  value={player.fieldOfView}
                  min={45}
                  max={110}
                  step={1}
                  onChange={(v) =>
                    onMutateObject((obj) => {
                      const p = getComponent(obj, "PlayerControllerComponent");
                      if (p) p.fieldOfView = v;
                    }, false)
                  }
                />
                <RemoveButton label="Retirer le contrôleur" onClick={() => removeComp("PlayerControllerComponent")} />
              </div>
            )}
          </Section>

          {/* Interactable */}
          <Section title="Interactions">
            {!interactable ? (
              <AddButton
                label="Rendre cet objet interactif"
                onClick={() =>
                  onMutateObject((obj) => {
                    obj.components.push({
                      type: "InteractableComponent",
                      enabled: true,
                      prompt: "Interagir",
                      maxDistance: 2.8,
                      action: "toggle_door",
                      openAngleDegrees: 90,
                      isOpen: false,
                      closedRotation: [...obj.transform.rotation],
                    });
                    if (!getComponent(obj, "BoxColliderComponent")) {
                      obj.components.push({
                        type: "BoxColliderComponent",
                        enabled: true,
                        size: [1, 1, 1],
                        offset: [0, 0, 0],
                        isTrigger: false,
                      });
                    }
                  }, false)
                }
              />
            ) : (
              <div className="space-y-2">
                <input
                  type="text"
                  value={interactable.prompt}
                  onChange={(e) => {
                    const val = e.target.value;
                    onMutateObject((obj) => {
                      const inter = getComponent(obj, "InteractableComponent");
                      if (inter) inter.prompt = val;
                    }, false);
                  }}
                  className="w-full px-2 py-1 text-[11px] rounded bg-slate-900 border border-slate-700 text-slate-200"
                />
                <button
                  type="button"
                  onClick={() =>
                    onMutateObject((obj) => {
                      const inter = getComponent(obj, "InteractableComponent");
                      if (inter) inter.action = inter.action === "toggle_door" ? "toggle_active" : "toggle_door";
                    }, false)
                  }
                  className="w-full px-2 py-1 text-[11px] rounded bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700"
                >
                  Action : {interactable.action === "toggle_door" ? "Porte" : "Activer / désactiver"}
                </button>
                {interactable.action === "toggle_door" && (
                  <button
                    type="button"
                    onClick={() =>
                      onMutateObject((obj) => {
                        const inter = getComponent(obj, "InteractableComponent");
                        if (inter) interactWithObject(obj, inter);
                      }, true)
                    }
                    className="w-full px-2 py-1 text-[11px] rounded bg-amber-500/20 hover:bg-amber-500/30 text-amber-200 border border-amber-500/40"
                  >
                    Ouvrir / fermer ({interactable.isOpen ? "ouverte" : "fermée"})
                  </button>
                )}
                <RemoveButton label="Retirer l'interaction" onClick={() => removeComp("InteractableComponent")} />
              </div>
            )}
          </Section>

          {/* Monster AI */}
          <Section title="Intelligence artificielle">
            {!monsterAI ? (
              <AddButton
                label="Ajouter une IA de monstre"
                onClick={() =>
                  onMutateObject((obj) => {
                    obj.components.push({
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
                      patrolPoints: [],
                      state: "patrol",
                      lastKnownPosition: null,
                      stateTimer: 0,
                      attackTimer: 0,
                      patrolIndex: 0,
                      lastDamage: 0,
                    });
                  }, false)
                }
              />
            ) : (
              <div className="space-y-2">
                <div className="flex items-center justify-between text-[11px]">
                  <span className="text-slate-400">État IA :</span>
                  <span className="px-2 py-0.5 rounded bg-red-950/70 border border-red-700/50 text-red-200 font-medium uppercase">
                    {monsterAI.state}
                  </span>
                </div>
                <SliderRow
                  label="Vitesse patrouille"
                  value={monsterAI.walkSpeed}
                  min={0.5}
                  max={15}
                  step={0.5}
                  onChange={(v) =>
                    onMutateObject((obj) => {
                      const ai = getComponent(obj, "MonsterAIComponent");
                      if (ai) ai.walkSpeed = v;
                    }, false)
                  }
                />
                <SliderRow
                  label="Vitesse poursuite"
                  value={monsterAI.chaseSpeed}
                  min={0.5}
                  max={20}
                  step={0.5}
                  onChange={(v) =>
                    onMutateObject((obj) => {
                      const ai = getComponent(obj, "MonsterAIComponent");
                      if (ai) ai.chaseSpeed = v;
                    }, false)
                  }
                />
                <SliderRow
                  label="Portée de vue"
                  value={monsterAI.sightRange}
                  min={1}
                  max={50}
                  step={1}
                  onChange={(v) =>
                    onMutateObject((obj) => {
                      const ai = getComponent(obj, "MonsterAIComponent");
                      if (ai) ai.sightRange = v;
                    }, false)
                  }
                />
                <div className="text-[11px] text-slate-400">
                  Points de patrouille : {monsterAI.patrolPoints.length}
                </div>
                <RemoveButton label="Retirer l'IA" onClick={() => removeComp("MonsterAIComponent")} />
              </div>
            )}
          </Section>

          {/* Health */}
          <Section title="Points de vie">
            {!health ? (
              <AddButton
                label="Ajouter 100 points de vie"
                onClick={() =>
                  onMutateObject((obj) => {
                    obj.components.push({
                      type: "HealthComponent",
                      enabled: true,
                      maximum: 100,
                      current: 100,
                    });
                  }, false)
                }
              />
            ) : (
              <div className="space-y-2">
                <div className="grid grid-cols-2 gap-2">
                  <div>
                    <div className="text-[10px] text-slate-400">Actuelle</div>
                    <NumInput
                      value={health.current}
                      min={0}
                      max={health.maximum}
                      step={5}
                      onChange={(v) =>
                        onMutateObject((obj) => {
                          const h = getComponent(obj, "HealthComponent");
                          if (h) h.current = v;
                        }, false)
                      }
                    />
                  </div>
                  <div>
                    <div className="text-[10px] text-slate-400">Max</div>
                    <NumInput
                      value={health.maximum}
                      min={1}
                      step={10}
                      onChange={(v) =>
                        onMutateObject((obj) => {
                          const h = getComponent(obj, "HealthComponent");
                          if (h) {
                            h.maximum = v;
                            h.current = Math.min(h.current, v);
                          }
                        }, false)
                      }
                    />
                  </div>
                </div>
                <RemoveButton label="Retirer les points de vie" onClick={() => removeComp("HealthComponent")} />
              </div>
            )}
          </Section>

          {/* Inventory */}
          <Section title="Inventaire">
            {!inventory ? (
              <AddButton
                label="Ajouter un inventaire"
                onClick={() =>
                  onMutateObject((obj) => {
                    obj.components.push({
                      type: "InventoryComponent",
                      enabled: true,
                      maxSlots: 12,
                      stackLimit: 99,
                      items: {},
                    });
                  }, false)
                }
              />
            ) : (
              <div className="space-y-1.5">
                <div className="text-[11px] text-slate-400">
                  Emplacements : {inventory.maxSlots} | Pile max : {inventory.stackLimit}
                </div>
                {Object.keys(inventory.items).length === 0 ? (
                  <div className="text-[11px] text-slate-500 italic">Inventaire vide</div>
                ) : (
                  <ul className="space-y-0.5 text-[11px] text-amber-200">
                    {Object.entries(inventory.items).map(([k, q]) => (
                      <li key={k}>• {k} : {q}</li>
                    ))}
                  </ul>
                )}
                <RemoveButton label="Retirer l'inventaire" onClick={() => removeComp("InventoryComponent")} />
              </div>
            )}
          </Section>

          {/* Pickup */}
          <Section title="Objet ramassable">
            {!pickup ? (
              <AddButton
                label="Ajouter un objet ramassable"
                onClick={() =>
                  onMutateObject((obj) => {
                    obj.components.push({
                      type: "ItemPickupComponent",
                      enabled: true,
                      itemId: "cle_laboratoire",
                      displayName: "Clé du laboratoire",
                      quantity: 1,
                    });
                  }, false)
                }
              />
            ) : (
              <div className="space-y-2">
                <input
                  type="text"
                  value={pickup.itemId}
                  onChange={(e) => {
                    const val = e.target.value;
                    onMutateObject((obj) => {
                      const p = getComponent(obj, "ItemPickupComponent");
                      if (p) p.itemId = val;
                    }, false);
                  }}
                  placeholder="ID objet"
                  className="w-full px-2 py-1 text-[11px] rounded bg-slate-900 border border-slate-700 text-slate-200"
                />
                <input
                  type="text"
                  value={pickup.displayName}
                  onChange={(e) => {
                    const val = e.target.value;
                    onMutateObject((obj) => {
                      const p = getComponent(obj, "ItemPickupComponent");
                      if (p) p.displayName = val;
                    }, false);
                  }}
                  placeholder="Nom affiché"
                  className="w-full px-2 py-1 text-[11px] rounded bg-slate-900 border border-slate-700 text-slate-200"
                />
                <RemoveButton label="Retirer l'objet ramassable" onClick={() => removeComp("ItemPickupComponent")} />
              </div>
            )}
          </Section>

          {/* Locked Door */}
          <Section title="Verrou de porte">
            {!locked ? (
              <AddButton
                label="Verrouiller avec une clé"
                onClick={() =>
                  onMutateObject((obj) => {
                    obj.components.push({
                      type: "LockedDoorComponent",
                      enabled: true,
                      requiredItemId: "cle_laboratoire",
                      consumeKey: false,
                      locked: true,
                      lockedMessage: "La porte est verrouillée.",
                      unlockedMessage: "La serrure s'ouvre.",
                    });
                  }, false)
                }
              />
            ) : (
              <div className="space-y-2">
                <input
                  type="text"
                  value={locked.requiredItemId}
                  onChange={(e) => {
                    const val = e.target.value;
                    onMutateObject((obj) => {
                      const l = getComponent(obj, "LockedDoorComponent");
                      if (l) l.requiredItemId = val;
                    }, false);
                  }}
                  placeholder="Clé requise"
                  className="w-full px-2 py-1 text-[11px] rounded bg-slate-900 border border-slate-700 text-slate-200"
                />
                <div className="flex items-center gap-3">
                  <CheckboxRow
                    label="Verrouillée"
                    checked={locked.locked}
                    onChange={(c) =>
                      onMutateObject((obj) => {
                        const l = getComponent(obj, "LockedDoorComponent");
                        if (l) l.locked = c;
                      }, false)
                    }
                  />
                  <CheckboxRow
                    label="Consommer clé"
                    checked={locked.consumeKey}
                    onChange={(c) =>
                      onMutateObject((obj) => {
                        const l = getComponent(obj, "LockedDoorComponent");
                        if (l) l.consumeKey = c;
                      }, false)
                    }
                  />
                </div>
                <RemoveButton label="Retirer le verrou" onClick={() => removeComp("LockedDoorComponent")} />
              </div>
            )}
          </Section>

          <Section title="Composants actifs">
            <div className="space-y-0.5 text-[11px] text-slate-400">
              {selectedObject.components.map((c, idx) => (
                <div key={`${c.type}-${idx}`}>• {c.type}</div>
              ))}
            </div>
          </Section>
        </div>
      )}
    </aside>
  );
};

const Section: React.FC<{ title: string; children: React.ReactNode }> = ({ title, children }) => (
  <div className="pt-2.5 border-t border-slate-800 space-y-2">
    <div className="text-[10px] font-semibold uppercase tracking-wider text-slate-400">{title}</div>
    {children}
  </div>
);

const CheckboxRow: React.FC<{ label: string; checked: boolean; onChange: (c: boolean) => void }> = ({
  label,
  checked,
  onChange,
}) => (
  <label className="flex items-center gap-1.5 text-[11px] text-slate-300 cursor-pointer">
    <input type="checkbox" checked={checked} onChange={(e) => onChange(e.target.checked)} />
    {label}
  </label>
);

const SliderRow: React.FC<{
  label: string;
  value: number;
  min: number;
  max: number;
  step: number;
  onChange: (v: number) => void;
}> = ({ label, value, min, max, step, onChange }) => (
  <div className="space-y-0.5">
    <div className="flex justify-between text-[11px] text-slate-400">
      <span>{label}</span>
      <span className="text-slate-300 tabular-nums">{value.toFixed(2)}</span>
    </div>
    <input
      type="range"
      min={min}
      max={max}
      step={step}
      value={value}
      onChange={(e) => onChange(parseFloat(e.target.value))}
      className="w-full accent-amber-500 h-1.5 bg-slate-800 rounded cursor-pointer"
    />
  </div>
);

const AddButton: React.FC<{ label: string; onClick: () => void }> = ({ label, onClick }) => (
  <button
    type="button"
    onClick={onClick}
    className="w-full px-2 py-1 text-[11px] rounded bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700"
  >
    + {label}
  </button>
);

const RemoveButton: React.FC<{ label: string; onClick: () => void }> = ({ label, onClick }) => (
  <button
    type="button"
    onClick={onClick}
    className="w-full px-2 py-1 text-[11px] rounded bg-red-950/50 hover:bg-red-900/60 text-red-200 border border-red-900/50"
  >
    {label}
  </button>
);
