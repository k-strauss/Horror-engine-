import React from "react";
import { FolderOpen, Keyboard, Plus, RotateCcw, X } from "lucide-react";
import {
  PROJECT_TEMPLATES,
  ProjectTemplateId,
  ShortcutItem,
} from "../engine/editorPhaseC";

interface ProjectManagerModalProps {
  open: boolean;
  currentSceneName: string;
  recentProjects: Array<{ name: string; template: ProjectTemplateId; updatedAt: string }>;
  onClose: () => void;
  onSelectTemplate: (templateId: ProjectTemplateId) => void;
  onLoadLocalScene: () => void;
}

export const ProjectManagerModal: React.FC<ProjectManagerModalProps> = ({
  open,
  currentSceneName,
  recentProjects,
  onClose,
  onSelectTemplate,
  onLoadLocalScene,
}) => {
  if (!open) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4">
      <div className="w-full max-w-2xl rounded-lg bg-[#10151F] border border-[#242D3D] shadow-2xl overflow-hidden">
        <div className="flex items-center justify-between px-4 py-3 bg-[#151B26] border-b border-[#242D3D]">
          <div className="text-sm font-semibold text-slate-100">
            Gestionnaire de projets HORROR ENGINE
          </div>
          <button
            type="button"
            onClick={onClose}
            className="p-1 rounded text-slate-400 hover:text-white hover:bg-[#1E2636]"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        <div className="p-4 space-y-4 text-xs">
          <div className="text-slate-400">
            Scène active : <span className="text-amber-300 font-medium">{currentSceneName}</span>
          </div>

          <div>
            <div className="text-[11px] font-semibold text-slate-300 mb-2">
              Créer à partir d'un modèle de projet
            </div>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-2.5">
              {PROJECT_TEMPLATES.map((tpl) => (
                <button
                  key={tpl.id}
                  type="button"
                  onClick={() => onSelectTemplate(tpl.id)}
                  className="text-left p-3 rounded bg-[#151B26] hover:bg-[#1C2433] border border-[#242D3D] hover:border-amber-500/50 transition-colors space-y-1.5"
                >
                  <div className="flex items-center justify-between text-slate-100 font-semibold">
                    <span>{tpl.name}</span>
                    <Plus className="w-3.5 h-3.5 text-amber-400 shrink-0" />
                  </div>
                  <p className="text-[11px] text-slate-400 leading-relaxed">{tpl.description}</p>
                </button>
              ))}
            </div>
          </div>

          <div className="pt-3 border-t border-[#242D3D] flex items-center justify-between gap-4">
            <div className="min-w-0 flex-1">
              <div className="text-[11px] font-semibold text-slate-300 mb-1">Projets récents</div>
              {recentProjects.length === 0 ? (
                <div className="text-slate-500">Aucun projet récent enregistré.</div>
              ) : (
                <div className="space-y-1">
                  {recentProjects.slice(0, 4).map((p, idx) => (
                    <div
                      key={`${p.name}-${idx}`}
                      className="flex items-center justify-between px-2 py-1 rounded bg-[#0B0E14] border border-[#242D3D] text-[11px]"
                    >
                      <span className="text-slate-200 truncate">{p.name}</span>
                      <span className="font-mono text-[10px] text-slate-500">
                        {p.template} · {p.updatedAt}
                      </span>
                    </div>
                  ))}
                </div>
              )}
            </div>
            <button
              type="button"
              onClick={() => {
                onLoadLocalScene();
                onClose();
              }}
              className="flex items-center gap-1.5 px-3 py-2 rounded bg-[#182030] hover:bg-[#222C40] border border-[#242D3D] text-slate-100 shrink-0"
            >
              <FolderOpen className="w-3.5 h-3.5" />
              Ouvrir la sauvegarde locale
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};

interface KeymapModalProps {
  open: boolean;
  shortcuts: ShortcutItem[];
  onClose: () => void;
  onUpdateBinding: (action: string, binding: string) => void;
  onResetDefaults: () => void;
}

export const KeymapModal: React.FC<KeymapModalProps> = ({
  open,
  shortcuts,
  onClose,
  onUpdateBinding,
  onResetDefaults,
}) => {
  if (!open) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4">
      <div className="w-full max-w-lg rounded-lg bg-[#10151F] border border-[#242D3D] shadow-2xl overflow-hidden">
        <div className="flex items-center justify-between px-4 py-3 bg-[#151B26] border-b border-[#242D3D]">
          <div className="flex items-center gap-2 text-sm font-semibold text-slate-100">
            <Keyboard className="w-4 h-4 text-amber-400" />
            Raccourcis clavier de l'éditeur
          </div>
          <button
            type="button"
            onClick={onClose}
            className="p-1 rounded text-slate-400 hover:text-white hover:bg-[#1E2636]"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        <div className="p-4 space-y-2 max-h-96 overflow-y-auto text-xs">
          {shortcuts.map((item) => (
            <div
              key={item.action}
              className="flex items-center justify-between gap-3 px-2.5 py-1.5 rounded bg-[#151B26] border border-[#242D3D]"
            >
              <span className="text-slate-200">{item.label}</span>
              <input
                type="text"
                value={item.binding}
                onChange={(e) => onUpdateBinding(item.action, e.target.value)}
                className="w-28 px-2 py-0.5 text-center font-mono text-[11px] rounded bg-[#0B0E14] border border-[#242D3D] text-amber-300"
              />
            </div>
          ))}
        </div>

        <div className="flex items-center justify-between px-4 py-2.5 bg-[#151B26] border-t border-[#242D3D] text-xs">
          <button
            type="button"
            onClick={onResetDefaults}
            className="flex items-center gap-1.5 px-2.5 py-1 rounded bg-[#10151F] hover:bg-[#1E2636] border border-[#242D3D] text-slate-300"
          >
            <RotateCcw className="w-3.5 h-3.5" />
            Réinitialiser par défaut
          </button>
          <button
            type="button"
            onClick={onClose}
            className="px-3 py-1 rounded bg-amber-500/20 hover:bg-amber-500/30 border border-amber-500/40 text-amber-200 font-medium"
          >
            Fermer
          </button>
        </div>
      </div>
    </div>
  );
};

interface UnsavedChangesModalProps {
  open: boolean;
  sceneName: string;
  onSaveAndContinue: () => void;
  onDiscardAndContinue: () => void;
  onCancel: () => void;
}

export const UnsavedChangesModal: React.FC<UnsavedChangesModalProps> = ({
  open,
  sceneName,
  onSaveAndContinue,
  onDiscardAndContinue,
  onCancel,
}) => {
  if (!open) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4">
      <div className="w-full max-w-md rounded-lg bg-[#10151F] border border-[#242D3D] shadow-2xl overflow-hidden">
        <div className="px-4 py-3 bg-[#151B26] border-b border-[#242D3D] text-sm font-semibold text-slate-100">
          Modifications non sauvegardées
        </div>
        <div className="p-4 text-xs text-slate-300 space-y-2">
          <p>
            La scène <span className="font-medium text-amber-300">{sceneName}</span> contient des modifications non enregistrées.
          </p>
          <p className="text-slate-400">Voulez-vous sauvegarder avant de changer de projet ?</p>
        </div>
        <div className="flex items-center justify-end gap-2 px-4 py-3 bg-[#151B26] border-t border-[#242D3D] text-xs">
          <button
            type="button"
            onClick={onCancel}
            className="px-3 py-1.5 rounded bg-[#10151F] hover:bg-[#1E2636] border border-[#242D3D] text-slate-300"
          >
            Annuler
          </button>
          <button
            type="button"
            onClick={onDiscardAndContinue}
            className="px-3 py-1.5 rounded bg-red-950/70 hover:bg-red-900 border border-red-800/60 text-red-200"
          >
            Ignorer les changements
          </button>
          <button
            type="button"
            onClick={onSaveAndContinue}
            className="px-3 py-1.5 rounded bg-amber-500/20 hover:bg-amber-500/30 border border-amber-500/50 text-amber-200 font-medium"
          >
            Sauvegarder et continuer
          </button>
        </div>
      </div>
    </div>
  );
};
