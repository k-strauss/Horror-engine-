import React from "react";
import { RotateCcw, Square } from "lucide-react";
import { FPSHudSnapshot } from "../engine/gameplay";

interface PlayHudProps {
  hud: FPSHudSnapshot;
  onStopPlay: () => void;
  onRespawnDemo: () => void;
}

const STATE_LABELS: Record<string, string> = {
  patrol: "Patrouille",
  suspicion: "Suspicion",
  search: "Recherche",
  chase: "Poursuite",
  attack: "Attaque",
};

export const PlayHud: React.FC<PlayHudProps> = ({ hud, onStopPlay, onRespawnDemo }) => {
  const healthPct = Math.max(0, Math.min(100, (hud.healthCurrent / Math.max(1, hud.healthMax)) * 100));

  return (
    <div className="pointer-events-none absolute inset-0 z-30 flex flex-col justify-between p-4">
      {/* Top Bar */}
      <div className="flex items-start justify-between">
        <div className="pointer-events-auto flex items-center gap-2">
          <button
            type="button"
            onClick={onStopPlay}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded bg-red-950/90 hover:bg-red-900 border border-red-700/70 text-xs font-medium text-red-100 shadow-lg"
          >
            <Square className="w-3.5 h-3.5 fill-current" />
            ARRÊTER LE JEU (Échap)
          </button>
          {hud.monsterState && (
            <div className="px-2.5 py-1 rounded bg-[#0f141e]/90 border border-slate-700/80 text-xs text-slate-300">
              IA Monstre :{" "}
              <span
                className={
                  hud.monsterState === "chase" || hud.monsterState === "attack"
                    ? "text-red-400 font-semibold"
                    : "text-amber-300 font-medium"
                }
              >
                {STATE_LABELS[hud.monsterState] ?? hud.monsterState}
              </span>
            </div>
          )}
        </div>

        {/* Health & Inventory */}
        <div className="flex flex-col items-end gap-2">
          <div className="w-52 p-2.5 rounded bg-[#0f141e]/90 border border-slate-700/80">
            <div className="flex justify-between text-[11px] mb-1">
              <span className="text-slate-300 font-medium">Points de vie</span>
              <span className="text-slate-200 tabular-nums">
                {Math.round(hud.healthCurrent)} / {Math.round(hud.healthMax)}
              </span>
            </div>
            <div className="w-full h-2 rounded bg-slate-800 overflow-hidden">
              <div
                className="h-full bg-red-600 transition-all duration-150"
                style={{ width: `${healthPct}%` }}
              />
            </div>
          </div>

          <div className="min-w-52 px-2.5 py-1.5 rounded bg-[#0f141e]/90 border border-slate-700/80 text-[11px] text-slate-300">
            <span className="text-slate-400">Inventaire : </span>
            {hud.inventoryItems.length === 0 ? (
              <span className="text-slate-500 italic">vide</span>
            ) : (
              <span className="text-amber-300 font-medium">
                {hud.inventoryItems.map(([k, v]) => `${k} x${v}`).join(", ")}
              </span>
            )}
          </div>
        </div>
      </div>

      {/* Center Crosshair & Prompt */}
      <div className="flex flex-col items-center justify-center gap-2">
        {hud.isDead ? (
          <div className="pointer-events-auto flex flex-col items-center gap-3 p-6 rounded-lg bg-[#12080a]/95 border border-red-800/70 shadow-2xl">
            <div className="text-xl font-bold text-red-400 tracking-wide">VOUS AVEZ ÉTÉ ÉLIMINÉ</div>
            <div className="flex gap-2">
              <button
                type="button"
                onClick={onRespawnDemo}
                className="flex items-center gap-1.5 px-3 py-1.5 rounded bg-amber-600 hover:bg-amber-500 text-xs font-medium text-white"
              >
                <RotateCcw className="w-3.5 h-3.5" />
                Réinitialiser et rejouer
              </button>
              <button
                type="button"
                onClick={onStopPlay}
                className="px-3 py-1.5 rounded bg-slate-800 hover:bg-slate-700 text-xs text-slate-200"
              >
                Retour à l'éditeur
              </button>
            </div>
          </div>
        ) : (
          <>
            <div className="text-xl font-light text-white/85 drop-shadow">+</div>
            {hud.prompt && (
              <div className="px-3 py-1 rounded bg-[#0f141e]/90 border border-amber-500/60 text-xs font-medium text-amber-200">
                [E] — {hud.prompt}
              </div>
            )}
          </>
        )}
      </div>

      {/* Bottom Interaction & Controls Hint */}
      <div className="flex flex-col items-center gap-1.5">
        {hud.lastInteraction && (
          <div className="px-3 py-1 rounded bg-[#0f141e]/90 border border-slate-700/70 text-xs text-slate-200">
            {hud.lastInteraction}
          </div>
        )}
        <div className="px-3 py-1 rounded bg-[#0b0e15]/85 text-[11px] text-slate-400">
          ZQSD / WASD : bouger | Maj : courir | Espace : sauter | E : interagir | Clic vue 3D : capture souris | Échap : quitter
        </div>
      </div>
    </div>
  );
};
