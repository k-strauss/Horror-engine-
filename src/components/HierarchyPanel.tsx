import React, { useMemo, useRef, useState } from "react";
import {
  ChevronDown,
  ChevronRight,
  Copy,
  Download,
  Eye,
  EyeOff,
  FolderPlus,
  FolderOpen,
  RotateCcw,
  Save,
  Search,
  Trash2,
} from "lucide-react";
import { GameObjectData, ObjectKind, SceneData } from "../engine/types";

interface HierarchyPanelProps {
  scene: SceneData;
  selectedIds: string[];
  fileStatus: string;
  collapsed: boolean;
  onToggleCollapse: () => void;
  onSelect: (id: string | null, additive: boolean) => void;
  onCreateObject: (kind: ObjectKind) => void;
  onDeleteSelected: () => void;
  onDuplicateSelected: () => void;
  onGroupSelected: () => void;
  onToggleActive: (id: string) => void;
  onReparentToRoot: (id: string) => void;
  onSaveLocal: () => void;
  onLoadLocal: () => void;
  onExportJson: () => void;
  onImportJson: (text: string, filename: string) => void;
  onResetDemo: () => void;
}

const CREATE_BUTTONS: Array<{ kind: ObjectKind; label: string }> = [
  { kind: "empty", label: "+ Vide" },
  { kind: "cube", label: "+ Cube" },
  { kind: "sphere", label: "+ Sphère" },
  { kind: "cylinder", label: "+ Cylindre" },
  { kind: "floor", label: "+ Sol" },
  { kind: "wall", label: "+ Mur" },
  { kind: "door", label: "+ Porte" },
  { kind: "light", label: "+ Lumière pt." },
  { kind: "directional_light", label: "+ Lumière dir." },
  { kind: "camera", label: "+ Caméra" },
  { kind: "monster", label: "+ Monstre" },
];

export const HierarchyPanel: React.FC<HierarchyPanelProps> = ({
  scene,
  selectedIds,
  fileStatus,
  collapsed,
  onToggleCollapse,
  onSelect,
  onCreateObject,
  onDeleteSelected,
  onDuplicateSelected,
  onGroupSelected,
  onToggleActive,
  onReparentToRoot,
  onSaveLocal,
  onLoadLocal,
  onExportJson,
  onImportJson,
  onResetDemo,
}) => {
  const [expandedMap, setExpandedMap] = useState<Record<string, boolean>>({});
  const [searchQuery, setSearchQuery] = useState("");
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const selectedSet = useMemo(() => new Set(selectedIds), [selectedIds]);
  const normalizedQuery = searchQuery.trim().toLowerCase();

  const matchesSearch = (obj: GameObjectData): boolean => {
    if (!normalizedQuery) return true;
    if (obj.name.toLowerCase().includes(normalizedQuery)) return true;
    return obj.children.some(matchesSearch);
  };

  const toggleExpand = (id: string, e: React.MouseEvent) => {
    e.stopPropagation();
    setExpandedMap((prev) => ({ ...prev, [id]: !(prev[id] ?? true) }));
  };

  const renderNode = (obj: GameObjectData, depth = 0): React.ReactNode => {
    if (!matchesSearch(obj)) return null;
    const hasChildren = obj.children.length > 0;
    const isExpanded = normalizedQuery ? true : expandedMap[obj.id] ?? true;
    const isSelected = selectedSet.has(obj.id);

    return (
      <div key={obj.id}>
        <div
          onClick={(e) => onSelect(obj.id, e.ctrlKey || e.metaKey)}
          style={{ paddingLeft: `${8 + depth * 12}px` }}
          className={`group flex items-center gap-1.5 py-1 pr-1.5 text-xs rounded cursor-pointer transition-colors ${
            isSelected
              ? "bg-amber-500/15 text-amber-200 border border-amber-500/40"
              : "text-slate-300 hover:bg-[#151B26] border border-transparent"
          } ${!obj.active ? "opacity-50" : ""}`}
        >
          {hasChildren ? (
            <button
              type="button"
              onClick={(e) => toggleExpand(obj.id, e)}
              className="p-0.5 text-slate-400 hover:text-white shrink-0"
              aria-label="Déplier"
            >
              {isExpanded ? <ChevronDown className="w-3 h-3" /> : <ChevronRight className="w-3 h-3" />}
            </button>
          ) : (
            <span className="w-4 inline-block text-center text-slate-600 shrink-0">·</span>
          )}
          {obj.prefabLink && (
            <span className="font-mono text-[10px] text-sky-400 shrink-0" title={`Prefab : ${obj.prefabLink.prefabName}`}>
              [P]
            </span>
          )}
          <span className="truncate flex-1">{obj.name}</span>
          {depth > 0 && isSelected && (
            <button
              type="button"
              onClick={(e) => {
                e.stopPropagation();
                onReparentToRoot(obj.id);
              }}
              className="text-[10px] text-slate-400 hover:text-amber-300 px-1 shrink-0"
              title="Détacher à la racine"
            >
              Racine
            </button>
          )}
          <button
            type="button"
            onClick={(e) => {
              e.stopPropagation();
              onToggleActive(obj.id);
            }}
            className="opacity-0 group-hover:opacity-100 focus:opacity-100 p-0.5 text-slate-400 hover:text-slate-100 shrink-0"
            title={obj.active ? "Masquer l'objet" : "Afficher l'objet"}
          >
            {obj.active ? <Eye className="w-3 h-3" /> : <EyeOff className="w-3 h-3" />}
          </button>
        </div>
        {hasChildren && isExpanded && (
          <div>{obj.children.map((child) => renderNode(child, depth + 1))}</div>
        )}
      </div>
    );
  };

  if (collapsed) {
    return (
      <div className="w-9 shrink-0 h-full bg-[#10151F] border-r border-[#242D3D] flex flex-col items-center py-2">
        <button
          type="button"
          onClick={onToggleCollapse}
          className="px-1.5 py-2 text-[11px] font-medium text-slate-300 hover:text-amber-300"
          title="Déplier la hiérarchie"
        >
          ▸
        </button>
      </div>
    );
  }

  return (
    <aside className="w-64 shrink-0 h-full flex flex-col bg-[#10151F] border-r border-[#242D3D] overflow-hidden">
      <div className="flex items-center justify-between px-3 py-2 bg-[#151B26] border-b border-[#242D3D]">
        <span className="text-xs font-semibold tracking-wide text-slate-200">
          Hiérarchie
        </span>
        <div className="flex items-center gap-1">
          <button
            type="button"
            title="Dupliquer la sélection (Ctrl+D)"
            disabled={selectedIds.length === 0}
            onClick={onDuplicateSelected}
            className="p-1 rounded text-slate-400 hover:text-slate-100 hover:bg-[#1E2636] disabled:opacity-35"
          >
            <Copy className="w-3.5 h-3.5" />
          </button>
          <button
            type="button"
            title="Grouper la sélection (Ctrl+G)"
            disabled={selectedIds.length === 0}
            onClick={onGroupSelected}
            className="p-1 rounded text-slate-400 hover:text-slate-100 hover:bg-[#1E2636] disabled:opacity-35"
          >
            <FolderPlus className="w-3.5 h-3.5" />
          </button>
          <button
            type="button"
            title="Réinitialiser la scène"
            onClick={onResetDemo}
            className="p-1 rounded text-slate-400 hover:text-amber-300 hover:bg-[#1E2636]"
          >
            <RotateCcw className="w-3.5 h-3.5" />
          </button>
          <button
            type="button"
            onClick={onToggleCollapse}
            className="px-1.5 py-0.5 rounded text-[11px] text-slate-400 hover:text-white hover:bg-[#1E2636]"
            title="Réduire le panneau"
          >
            ◂
          </button>
        </div>
      </div>

      <div className="px-2.5 py-2 border-b border-[#242D3D] space-y-1.5">
        <div className="flex items-center justify-between text-[11px] text-slate-300">
          <span className="truncate font-medium text-amber-300/95">{scene.name}</span>
          <span className="font-mono text-[10px] text-slate-400 shrink-0 ml-2">
            {scene.objects.length} racine(s)
          </span>
        </div>
        <div className="relative">
          <Search className="w-3.5 h-3.5 text-slate-500 absolute left-2 top-1/2 -translate-y-1/2 pointer-events-none" />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Filtrer les objets..."
            className="w-full pl-7 pr-2 py-1 text-[11px] rounded bg-[#0B0E14] border border-[#242D3D] text-slate-200 placeholder:text-slate-500 focus:outline-none focus:border-amber-500"
          />
        </div>
      </div>

      <div className="flex-1 overflow-y-auto p-1.5 space-y-0.5">
        {scene.objects.map((root) => renderNode(root, 0))}
      </div>

      <div className="p-2.5 border-t border-[#242D3D] bg-[#131924] space-y-2">
        <div>
          <div className="text-[11px] font-medium text-slate-400 mb-1.5">
            Ajouter à la scène
          </div>
          <div className="grid grid-cols-2 gap-1">
            {CREATE_BUTTONS.map((btn) => (
              <button
                key={btn.kind}
                type="button"
                onClick={() => onCreateObject(btn.kind)}
                className="px-2 py-1 text-[11px] text-left rounded bg-[#182030] hover:bg-[#222C40] text-slate-200 border border-[#242D3D] truncate whitespace-nowrap"
              >
                {btn.label}
              </button>
            ))}
          </div>
          <button
            type="button"
            disabled={selectedIds.length === 0}
            onClick={onDeleteSelected}
            className="mt-1.5 w-full flex items-center justify-center gap-1.5 px-2 py-1 text-[11px] rounded bg-red-950/60 hover:bg-red-900/70 disabled:opacity-40 disabled:pointer-events-none text-red-200 border border-red-800/50"
          >
            <Trash2 className="w-3 h-3" />
            Supprimer la sélection
          </button>
        </div>

        <div className="pt-2 border-t border-[#242D3D]">
          <div className="grid grid-cols-2 gap-1">
            <button
              type="button"
              onClick={onSaveLocal}
              className="flex items-center justify-center gap-1 px-2 py-1 text-[11px] rounded bg-[#182030] hover:bg-[#222C40] text-slate-200 border border-[#242D3D]"
            >
              <Save className="w-3 h-3" />
              Sauvegarder
            </button>
            <button
              type="button"
              onClick={onLoadLocal}
              className="flex items-center justify-center gap-1 px-2 py-1 text-[11px] rounded bg-[#182030] hover:bg-[#222C40] text-slate-200 border border-[#242D3D]"
            >
              <FolderOpen className="w-3 h-3" />
              Charger
            </button>
            <button
              type="button"
              onClick={onExportJson}
              className="flex items-center justify-center gap-1 px-2 py-1 text-[11px] rounded bg-[#182030] hover:bg-[#222C40] text-slate-200 border border-[#242D3D]"
            >
              <Download className="w-3 h-3" />
              Exporter .json
            </button>
            <button
              type="button"
              onClick={() => fileInputRef.current?.click()}
              className="flex items-center justify-center gap-1 px-2 py-1 text-[11px] rounded bg-[#182030] hover:bg-[#222C40] text-slate-200 border border-[#242D3D]"
            >
              <FolderOpen className="w-3 h-3" />
              Importer .json
            </button>
          </div>
          <input
            ref={fileInputRef}
            type="file"
            accept=".json,application/json"
            className="hidden"
            onChange={(e) => {
              const file = e.target.files?.[0];
              if (!file) return;
              const reader = new FileReader();
              reader.onload = () => {
                if (typeof reader.result === "string") {
                  onImportJson(reader.result, file.name);
                }
              };
              reader.readAsText(file);
              e.target.value = "";
            }}
          />
          <div className="mt-1.5 text-[10px] text-slate-400 truncate" title={fileStatus}>
            {fileStatus}
          </div>
        </div>
      </div>
    </aside>
  );
};
