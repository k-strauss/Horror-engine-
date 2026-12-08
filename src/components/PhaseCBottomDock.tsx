import React, { useMemo, useRef, useState } from "react";
import {
  ChevronDown,
  ChevronUp,
  FolderOpen,
  Move,
  Maximize2,
  Package,
  RotateCw,
  Search,
  Star,
  Terminal,
  Trash2,
  Upload,
  Volume2,
  VolumeX,
} from "lucide-react";
import {
  AssetKind,
  ConsoleLogEntry,
  ConsoleLogLevel,
  PrefabDocument,
  VirtualAssetEntry,
} from "../engine/editorPhaseC";
import {
  CoordinateSpace,
  EditorSettings,
  ParticleStyle,
  PlaybackMode,
  TransformAxis,
  TransformMode,
} from "../engine/types";

export type BottomDockTab = "assets" | "prefabs" | "console" | "tools" | "debug";

interface PhaseCBottomDockProps {
  activeTab: BottomDockTab;
  onChangeTab: (tab: BottomDockTab) => void;
  collapsed: boolean;
  onToggleCollapse: () => void;
  // Assets & Prefabs
  assets: VirtualAssetEntry[];
  prefabs: Record<string, PrefabDocument>;
  onInstantiatePrefab: (guid: string) => void;
  onDeletePrefab: (guid: string) => void;
  onToggleAssetFavorite: (guid: string) => void;
  onCreateFolderAsset: (name: string) => void;
  // Console
  logs: ConsoleLogEntry[];
  onClearLogs: () => void;
  // Tools & Render
  settings: EditorSettings;
  physicsEnabled: boolean;
  physicsGravity: [number, number, number];
  physicsContacts: number;
  audioMaster: number;
  audioSfx: number;
  audioAmbiance: number;
  audioMusic: number;
  musicPlaying: boolean;
  onUpdateSettings: (patch: Partial<EditorSettings>) => void;
  onUploadPanorama: (url: string, name: string) => void;
  onTogglePhysics: (enabled: boolean) => void;
  onChangeGravity: (g: [number, number, number]) => void;
  onAudioMaster: (v: number) => void;
  onAudioSfx: (v: number) => void;
  onAudioAmbiance: (v: number) => void;
  onAudioMusic: (v: number) => void;
  onToggleMusic: () => void;
  // Debug runtime metrics
  metrics: { fps: number; frameMs: number };
  objectCount: number;
  meshCount: number;
  lightCount: number;
  colliderCount: number;
  playbackMode: PlaybackMode;
  undoDepth: number;
  redoDepth: number;
}

export const PhaseCBottomDock: React.FC<PhaseCBottomDockProps> = ({
  activeTab,
  onChangeTab,
  collapsed,
  onToggleCollapse,
  assets,
  prefabs,
  onInstantiatePrefab,
  onDeletePrefab,
  onToggleAssetFavorite,
  onCreateFolderAsset,
  logs,
  onClearLogs,
  settings,
  physicsEnabled,
  physicsGravity,
  physicsContacts,
  audioMaster,
  audioSfx,
  audioAmbiance,
  audioMusic,
  musicPlaying,
  onUpdateSettings,
  onUploadPanorama,
  onTogglePhysics,
  onChangeGravity,
  onAudioMaster,
  onAudioSfx,
  onAudioAmbiance,
  onAudioMusic,
  onToggleMusic,
  metrics,
  objectCount,
  meshCount,
  lightCount,
  colliderCount,
  playbackMode,
  undoDepth,
  redoDepth,
}) => {
  const [assetSearch, setAssetSearch] = useState("");
  const [assetKindFilter, setAssetKindFilter] = useState<AssetKind | "all">("all");
  const [onlyFavorites, setOnlyFavorites] = useState(false);
  const [selectedAssetGuid, setSelectedAssetGuid] = useState<string | null>(null);
  const [newFolderName, setNewFolderName] = useState("");
  const [logLevelFilter, setLogLevelFilter] = useState<ConsoleLogLevel | "all">("all");
  const [logSearch, setLogSearch] = useState("");
  const panoInputRef = useRef<HTMLInputElement | null>(null);

  const filteredAssets = useMemo(() => {
    const q = assetSearch.trim().toLowerCase();
    return assets.filter((a) => {
      if (assetKindFilter !== "all" && a.kind !== assetKindFilter) return false;
      if (onlyFavorites && !a.favorite) return false;
      if (q && !a.name.toLowerCase().includes(q) && !a.path.toLowerCase().includes(q) && !a.guid.includes(q)) {
        return false;
      }
      return true;
    });
  }, [assets, assetKindFilter, assetSearch, onlyFavorites]);

  const selectedAsset = useMemo(
    () => assets.find((a) => a.guid === selectedAssetGuid) ?? null,
    [assets, selectedAssetGuid],
  );

  const filteredLogs = useMemo(() => {
    const q = logSearch.trim().toLowerCase();
    return logs.filter((entry) => {
      if (logLevelFilter !== "all" && entry.level !== logLevelFilter) return false;
      if (q && !entry.message.toLowerCase().includes(q) && !entry.source.toLowerCase().includes(q)) {
        return false;
      }
      return true;
    });
  }, [logs, logLevelFilter, logSearch]);

  const errorCount = logs.filter((l) => l.level === "error").length;
  const warnCount = logs.filter((l) => l.level === "warning").length;

  return (
    <section className="w-full shrink-0 bg-[#10151F] border-t border-[#242D3D] flex flex-col">
      {/* Tab Strip Header */}
      <div className="flex items-center justify-between px-2.5 py-1 bg-[#151B26] border-b border-[#242D3D] text-xs">
        <div className="flex items-center gap-1 overflow-x-auto">
          {(
            [
              ["assets", `Explorateur (${assets.length})`],
              ["prefabs", `Prefabs (${Object.keys(prefabs).length})`],
              ["console", `Console (${logs.length})`],
              ["tools", "Outils & Rendu"],
              ["debug", "Débogage Runtime"],
            ] as Array<[BottomDockTab, string]>
          ).map(([tabId, label]) => (
            <button
              key={tabId}
              type="button"
              onClick={() => {
                onChangeTab(tabId);
                if (collapsed) onToggleCollapse();
              }}
              className={`px-2.5 py-1 rounded text-[11px] font-medium whitespace-nowrap shrink-0 transition-colors ${
                activeTab === tabId && !collapsed
                  ? "bg-amber-500/15 text-amber-200 border border-amber-500/40"
                  : "text-slate-400 hover:text-slate-100 border border-transparent"
              }`}
            >
              {label}
            </button>
          ))}
        </div>

        <div className="flex items-center gap-3 text-[11px] text-slate-400 font-mono shrink-0">
          {!collapsed && (errorCount > 0 || warnCount > 0) && (
            <span className="text-amber-300">
              {warnCount} avert. · {errorCount} err.
            </span>
          )}
          <button
            type="button"
            onClick={onToggleCollapse}
            className="flex items-center gap-1 px-2 py-0.5 rounded bg-[#10151F] hover:bg-[#1E2636] text-slate-300 border border-[#242D3D]"
          >
            {collapsed ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
            {collapsed ? "Ouvrir" : "Réduire"}
          </button>
        </div>
      </div>

      {!collapsed && (
        <div className="h-48 overflow-hidden flex">
          {/* ASSETS BROWSER TAB */}
          {activeTab === "assets" && (
            <div className="flex w-full h-full">
              <div className="flex-1 flex flex-col p-2.5 overflow-hidden">
                <div className="flex flex-wrap items-center gap-2 mb-2">
                  <div className="relative w-52">
                    <Search className="w-3.5 h-3.5 text-slate-500 absolute left-2 top-1/2 -translate-y-1/2 pointer-events-none" />
                    <input
                      type="text"
                      value={assetSearch}
                      onChange={(e) => setAssetSearch(e.target.value)}
                      placeholder="Rechercher ressource ou GUID..."
                      className="w-full pl-7 pr-2 py-1 text-[11px] rounded bg-[#0B0E14] border border-[#242D3D] text-slate-200"
                    />
                  </div>
                  {(["all", "scene", "prefab", "material", "audio", "folder"] as const).map((k) => (
                    <button
                      key={k}
                      type="button"
                      onClick={() => setAssetKindFilter(k)}
                      className={`px-2 py-0.5 text-[11px] rounded border whitespace-nowrap ${
                        assetKindFilter === k
                          ? "bg-amber-500/15 border-amber-500/40 text-amber-200"
                          : "bg-[#151B26] border-[#242D3D] text-slate-400 hover:text-slate-200"
                      }`}
                    >
                      {k === "all" ? "Tous" : k}
                    </button>
                  ))}
                  <button
                    type="button"
                    onClick={() => setOnlyFavorites((f) => !f)}
                    className={`px-2 py-0.5 text-[11px] rounded border whitespace-nowrap ${
                      onlyFavorites
                        ? "bg-amber-500/15 border-amber-500/40 text-amber-200"
                        : "bg-[#151B26] border-[#242D3D] text-slate-400"
                    }`}
                  >
                    Favoris
                  </button>
                  <div className="ml-auto flex items-center gap-1">
                    <input
                      type="text"
                      value={newFolderName}
                      onChange={(e) => setNewFolderName(e.target.value)}
                      placeholder="Nouveau dossier"
                      className="w-28 px-2 py-0.5 text-[11px] rounded bg-[#0B0E14] border border-[#242D3D] text-slate-200"
                    />
                    <button
                      type="button"
                      onClick={() => {
                        if (newFolderName.trim()) {
                          onCreateFolderAsset(newFolderName.trim());
                          setNewFolderName("");
                        }
                      }}
                      className="px-2 py-0.5 text-[11px] rounded bg-[#182030] hover:bg-[#222C40] border border-[#242D3D] text-slate-200"
                    >
                      + Dossier
                    </button>
                  </div>
                </div>

                <div className="flex-1 overflow-y-auto grid grid-cols-2 lg:grid-cols-4 gap-1.5 content-start pr-1">
                  {filteredAssets.map((asset) => {
                    const isSelected = asset.guid === selectedAssetGuid;
                    return (
                      <div
                        key={asset.guid}
                        onClick={() => setSelectedAssetGuid(asset.guid)}
                        className={`flex items-center gap-2 p-2 rounded border cursor-pointer transition-colors ${
                          isSelected
                            ? "bg-amber-500/10 border-amber-500/45 text-slate-100"
                            : "bg-[#151B26] border-[#242D3D] text-slate-300 hover:border-slate-600"
                        }`}
                      >
                        {asset.kind === "prefab" ? (
                          <Package className="w-4 h-4 text-sky-400 shrink-0" />
                        ) : (
                          <FolderOpen className="w-4 h-4 text-amber-400/80 shrink-0" />
                        )}
                        <div className="min-w-0 flex-1">
                          <div className="text-[11px] font-medium truncate">{asset.name}</div>
                          <div className="text-[10px] text-slate-400 font-mono truncate">
                            {asset.kind} · {asset.guid.slice(0, 8)}
                          </div>
                        </div>
                        <button
                          type="button"
                          onClick={(e) => {
                            e.stopPropagation();
                            onToggleAssetFavorite(asset.guid);
                          }}
                          className={`p-0.5 shrink-0 ${asset.favorite ? "text-amber-400" : "text-slate-600 hover:text-slate-300"}`}
                          title="Basculer favori"
                        >
                          <Star className="w-3.5 h-3.5 fill-current" />
                        </button>
                      </div>
                    );
                  })}
                </div>
              </div>

              <div className="w-72 shrink-0 border-l border-[#242D3D] bg-[#0D1119] p-2.5 text-[11px] space-y-1.5 overflow-y-auto">
                <div className="font-semibold text-slate-200">Métadonnées AssetDatabase</div>
                {!selectedAsset ? (
                  <div className="text-slate-500">Sélectionnez une ressource pour inspecter son GUID et son empreinte SHA-256.</div>
                ) : (
                  <div className="space-y-1">
                    <div className="text-slate-200 font-medium break-all">{selectedAsset.path}</div>
                    <div className="font-mono text-[10px] text-slate-400">GUID : {selectedAsset.guid}</div>
                    <div className="font-mono text-[10px] text-slate-400">SHA-256 : {selectedAsset.sha256Short}...</div>
                    <div className="font-mono text-[10px] text-slate-400">
                      Taille : {selectedAsset.sizeBytes} o · Dépendances : {selectedAsset.dependencies.length}
                    </div>
                    {selectedAsset.kind === "prefab" && prefabs[selectedAsset.guid] && (
                      <button
                        type="button"
                        onClick={() => onInstantiatePrefab(selectedAsset.guid)}
                        className="mt-1.5 w-full px-2 py-1 rounded bg-amber-500/20 hover:bg-amber-500/30 border border-amber-500/40 text-amber-200 font-medium"
                      >
                        Instancier dans la scène
                      </button>
                    )}
                  </div>
                )}
              </div>
            </div>
          )}

          {/* PREFABS TAB */}
          {activeTab === "prefabs" && (
            <div className="w-full p-2.5 overflow-y-auto">
              <div className="grid grid-cols-1 md:grid-cols-3 gap-2">
                {Object.values(prefabs).map((p) => (
                  <div
                    key={p.guid}
                    className="flex flex-col justify-between p-2.5 rounded bg-[#151B26] border border-[#242D3D] gap-2"
                  >
                    <div>
                      <div className="text-xs font-medium text-slate-100">{p.name}</div>
                      <div className="text-[10px] font-mono text-slate-400 mt-0.5">
                        GUID : {p.guid.slice(0, 12)} · {p.root.components.length} composant(s) · {p.root.children.length} enfant(s)
                      </div>
                    </div>
                    <div className="flex items-center gap-1.5">
                      <button
                        type="button"
                        onClick={() => onInstantiatePrefab(p.guid)}
                        className="flex-1 px-2 py-1 text-[11px] rounded bg-amber-500/20 hover:bg-amber-500/30 border border-amber-500/40 text-amber-200"
                      >
                        Instancier
                      </button>
                      <button
                        type="button"
                        onClick={() => onDeletePrefab(p.guid)}
                        className="p-1 rounded bg-red-950/60 hover:bg-red-900/70 border border-red-800/40 text-red-200"
                        title="Supprimer ce Prefab"
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* CONSOLE TAB */}
          {activeTab === "console" && (
            <div className="w-full flex flex-col p-2.5 overflow-hidden">
              <div className="flex items-center gap-2 mb-2">
                {(["all", "info", "warning", "error"] as const).map((lvl) => (
                  <button
                    key={lvl}
                    type="button"
                    onClick={() => setLogLevelFilter(lvl)}
                    className={`px-2 py-0.5 text-[11px] rounded border ${
                      logLevelFilter === lvl
                        ? "bg-amber-500/15 border-amber-500/40 text-amber-200"
                        : "bg-[#151B26] border-[#242D3D] text-slate-400"
                    }`}
                  >
                    {lvl === "all" ? "Tous" : lvl === "info" ? "Info" : lvl === "warning" ? "Avertissements" : "Erreurs"}
                  </button>
                ))}
                <input
                  type="text"
                  value={logSearch}
                  onChange={(e) => setLogSearch(e.target.value)}
                  placeholder="Filtrer les logs..."
                  className="w-56 px-2 py-0.5 text-[11px] rounded bg-[#0B0E14] border border-[#242D3D] text-slate-200"
                />
                <button
                  type="button"
                  onClick={onClearLogs}
                  className="ml-auto flex items-center gap-1 px-2 py-0.5 text-[11px] rounded bg-[#182030] hover:bg-[#222C40] border border-[#242D3D] text-slate-300"
                >
                  <Terminal className="w-3 h-3" />
                  Vider
                </button>
              </div>
              <div className="flex-1 overflow-y-auto font-mono text-[11px] space-y-1 bg-[#0B0E14] border border-[#242D3D] rounded p-2">
                {filteredLogs.length === 0 ? (
                  <div className="text-slate-500">Aucun événement enregistré.</div>
                ) : (
                  filteredLogs.map((log) => (
                    <div key={log.id} className="flex items-start gap-2">
                      <span className="text-slate-500 shrink-0">{log.timestamp}</span>
                      <span
                        className={`shrink-0 uppercase ${
                          log.level === "error"
                            ? "text-red-400"
                            : log.level === "warning"
                            ? "text-amber-300"
                            : "text-sky-400"
                        }`}
                      >
                        [{log.level}]
                      </span>
                      <span className="text-slate-400 shrink-0">{log.source}</span>
                      <span className="text-slate-200">{log.message}</span>
                    </div>
                  ))
                )}
              </div>
            </div>
          )}

          {/* TOOLS & RENDER TAB */}
          {activeTab === "tools" && (
            <div className="w-full p-2.5 overflow-y-auto grid grid-cols-1 md:grid-cols-3 gap-3 text-[11px]">
              <div className="p-2 rounded bg-[#151B26] border border-[#242D3D] space-y-2">
                <div className="font-semibold text-slate-200">Transformation & Accrochage</div>
                <div className="flex flex-wrap gap-1">
                  {(
                    [
                      ["Déplacer", "W", Move],
                      ["Tourner", "E", RotateCw],
                      ["Échelle", "R", Maximize2],
                    ] as Array<[TransformMode, string, typeof Move]>
                  ).map(([mode, key, Icon]) => (
                    <button
                      key={mode}
                      type="button"
                      onClick={() => onUpdateSettings({ mode })}
                      className={`flex items-center gap-1 px-2 py-0.5 rounded border ${
                        settings.mode === mode
                          ? "bg-amber-500/20 border-amber-500/50 text-amber-200"
                          : "bg-[#10151F] border-[#242D3D] text-slate-300"
                      }`}
                    >
                      <Icon className="w-3 h-3" />
                      {mode} ({key})
                    </button>
                  ))}
                </div>
                <div className="flex flex-wrap items-center gap-1.5">
                  {(["X", "Y", "Z", "XYZ"] as TransformAxis[]).map((axis) => (
                    <button
                      key={axis}
                      type="button"
                      onClick={() => onUpdateSettings({ axis })}
                      className={`px-1.5 py-0.5 rounded border ${
                        settings.axis === axis
                          ? "bg-amber-500/20 border-amber-500/50 text-amber-200"
                          : "bg-[#10151F] border-[#242D3D] text-slate-400"
                      }`}
                    >
                      {axis}
                    </button>
                  ))}
                  {(["Local", "Monde"] as CoordinateSpace[]).map((space) => (
                    <button
                      key={space}
                      type="button"
                      onClick={() => onUpdateSettings({ coordinateSpace: space })}
                      className={`px-2 py-0.5 rounded border ${
                        settings.coordinateSpace === space
                          ? "bg-amber-500/20 border-amber-500/50 text-amber-200"
                          : "bg-[#10151F] border-[#242D3D] text-slate-400"
                      }`}
                    >
                      {space}
                    </button>
                  ))}
                  <label className="flex items-center gap-1 text-slate-300 cursor-pointer ml-1">
                    <input
                      type="checkbox"
                      checked={settings.snapEnabled}
                      onChange={(e) => onUpdateSettings({ snapEnabled: e.target.checked })}
                    />
                    Snap
                  </label>
                </div>
              </div>

              <div className="p-2 rounded bg-[#151B26] border border-[#242D3D] space-y-2">
                <div className="font-semibold text-slate-200">Rendu PBR, IBL & Brouillard</div>
                <div className="flex flex-wrap gap-2 text-slate-300">
                  <label className="flex items-center gap-1 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={settings.shadowsEnabled}
                      onChange={(e) => onUpdateSettings({ shadowsEnabled: e.target.checked })}
                    />
                    Ombres
                  </label>
                  <label className="flex items-center gap-1 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={settings.environmentEnabled}
                      onChange={(e) => onUpdateSettings({ environmentEnabled: e.target.checked })}
                    />
                    IBL
                  </label>
                  <label className="flex items-center gap-1 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={settings.fogEnabled}
                      onChange={(e) => onUpdateSettings({ fogEnabled: e.target.checked })}
                    />
                    Brouillard
                  </label>
                  <label className="flex items-center gap-1 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={settings.bloomEnabled}
                      onChange={(e) => onUpdateSettings({ bloomEnabled: e.target.checked })}
                    />
                    Bloom
                  </label>
                </div>
                <div className="flex items-center gap-2">
                  <span className="text-slate-400">IBL ({settings.environmentIntensity.toFixed(2)})</span>
                  <input
                    type="range"
                    min={0}
                    max={3}
                    step={0.05}
                    value={settings.environmentIntensity}
                    onChange={(e) => onUpdateSettings({ environmentIntensity: parseFloat(e.target.value) })}
                    className="flex-1 accent-amber-500 h-1.5"
                  />
                  <button
                    type="button"
                    onClick={() => panoInputRef.current?.click()}
                    className="flex items-center gap-1 px-2 py-0.5 rounded bg-[#10151F] hover:bg-[#1E2636] border border-[#242D3D] text-slate-200"
                  >
                    <Upload className="w-3 h-3" />
                    HDRI
                  </button>
                  <input
                    ref={panoInputRef}
                    type="file"
                    accept="image/png,image/jpeg,image/webp"
                    className="hidden"
                    onChange={(e) => {
                      const file = e.target.files?.[0];
                      if (!file) return;
                      onUploadPanorama(URL.createObjectURL(file), file.name);
                      e.target.value = "";
                    }}
                  />
                </div>
              </div>

              <div className="p-2 rounded bg-[#151B26] border border-[#242D3D] space-y-2">
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-slate-200">Physique, Particules & Audio</span>
                  <button
                    type="button"
                    onClick={onToggleMusic}
                    className="flex items-center gap-1 px-2 py-0.5 rounded bg-[#10151F] border border-[#242D3D] text-slate-300"
                  >
                    {musicPlaying ? <Volume2 className="w-3 h-3" /> : <VolumeX className="w-3 h-3" />}
                    {musicPlaying ? "Stop" : "Musique"}
                  </button>
                </div>
                <div className="flex flex-wrap items-center gap-2">
                  <label className="flex items-center gap-1 text-slate-300 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={physicsEnabled}
                      onChange={(e) => onTogglePhysics(e.target.checked)}
                    />
                    Physique éditeur ({physicsContacts} contacts)
                  </label>
                  <input
                    type="number"
                    step={0.5}
                    value={physicsGravity[1]}
                    onChange={(e) => {
                      const y = parseFloat(e.target.value);
                      if (Number.isFinite(y)) onChangeGravity([physicsGravity[0], y, physicsGravity[2]]);
                    }}
                    className="w-16 px-1.5 py-0.5 font-mono rounded bg-[#0B0E14] border border-[#242D3D] text-slate-200"
                    title="Gravité Y"
                  />
                </div>
                <div className="flex items-center gap-2">
                  <label className="flex items-center gap-1 text-slate-300 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={settings.particlesEnabled}
                      onChange={(e) => onUpdateSettings({ particlesEnabled: e.target.checked })}
                    />
                    Particules
                  </label>
                  {(["Poussière", "Fumée", "Braises"] as ParticleStyle[]).map((style) => (
                    <button
                      key={style}
                      type="button"
                      onClick={() => onUpdateSettings({ particleStyle: style })}
                      className={`px-1.5 py-0.5 rounded border ${
                        settings.particleStyle === style
                          ? "bg-amber-500/20 border-amber-500/50 text-amber-200"
                          : "bg-[#10151F] border-[#242D3D] text-slate-400"
                      }`}
                    >
                      {style}
                    </button>
                  ))}
                  <input
                    type="range"
                    min={0}
                    max={1}
                    step={0.05}
                    value={audioMaster}
                    onChange={(e) => {
                      const val = parseFloat(e.target.value);
                      onAudioMaster(val);
                      onAudioSfx(audioSfx);
                      onAudioAmbiance(audioAmbiance);
                      onAudioMusic(audioMusic);
                    }}
                    className="w-16 accent-amber-500 h-1.5 ml-auto"
                    title="Volume général"
                  />
                </div>
              </div>
            </div>
          )}

          {/* DEBUG RUNTIME TAB */}
          {activeTab === "debug" && (
            <div className="w-full p-3 grid grid-cols-2 md:grid-cols-4 gap-3 text-xs">
              <div className="p-2.5 rounded bg-[#151B26] border border-[#242D3D]">
                <div className="text-[11px] text-slate-400">Cadence & Temps trame</div>
                <div className="font-mono text-base font-semibold text-slate-100 mt-1 tabular-nums">
                  {metrics.fps.toFixed(1)} FPS · {metrics.frameMs.toFixed(2)} ms
                </div>
              </div>
              <div className="p-2.5 rounded bg-[#151B26] border border-[#242D3D]">
                <div className="text-[11px] text-slate-400">Entités & Composants</div>
                <div className="font-mono text-base font-semibold text-slate-100 mt-1 tabular-nums">
                  {objectCount} objets · {meshCount} meshes
                </div>
                <div className="font-mono text-[11px] text-slate-400 mt-0.5 tabular-nums">
                  {lightCount} lumières · {colliderCount} colliders
                </div>
              </div>
              <div className="p-2.5 rounded bg-[#151B26] border border-[#242D3D]">
                <div className="text-[11px] text-slate-400">Runtime & Physique</div>
                <div className="font-mono text-base font-semibold text-amber-300 mt-1">
                  Mode : {playbackMode}
                </div>
                <div className="font-mono text-[11px] text-slate-400 mt-0.5 tabular-nums">
                  Contacts AABB : {physicsContacts}
                </div>
              </div>
              <div className="p-2.5 rounded bg-[#151B26] border border-[#242D3D]">
                <div className="text-[11px] text-slate-400">Historique Undo / Redo</div>
                <div className="font-mono text-base font-semibold text-slate-100 mt-1 tabular-nums">
                  {undoDepth} annuler · {redoDepth} rétablir
                </div>
              </div>
            </div>
          )}
        </div>
      )}
    </section>
  );
};
