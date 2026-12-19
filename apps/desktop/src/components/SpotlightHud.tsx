import React from "react";
import {
  Activity,
  Camera,
  FolderSearch,
  LayoutGrid,
  Maximize2,
  Mic,
  MicOff,
  Minus,
  Send,
  Sparkles,
} from "lucide-react";
import { NovaOrb, NovaState } from "./NovaOrb";
import { ConfirmationCard, PendingConfirmation } from "./ConfirmationCard";

interface SpotlightHudProps {
  novaState: NovaState;
  micActive: boolean;
  input: string;
  lastReply: string;
  pending: PendingConfirmation | null;
  onInputChange: (val: string) => void;
  onSend: (text: string) => void;
  onToggleMic: () => void;
  onOpenDashboard: () => void;
  onHide: () => void;
  onConfirm: (actionId: string, approved: boolean) => void;
}

const WAVE_BARS = [14, 24, 38, 22, 46, 30, 52, 28, 42, 20, 34, 18];

export const SpotlightHud: React.FC<SpotlightHudProps> = ({
  novaState,
  micActive,
  input,
  lastReply,
  pending,
  onInputChange,
  onSend,
  onToggleMic,
  onOpenDashboard,
  onHide,
  onConfirm,
}) => {
  const isAnimating = novaState === "listening" || novaState === "speaking" || novaState === "thinking";

  return (
    <div className="h-full w-full p-2 flex items-center justify-center">
      <div className="nova-glass w-full h-full rounded-2xl flex flex-col justify-between overflow-hidden">
        {/* Draggable Top Bar */}
        <header
          data-tauri-drag-region
          className="flex items-center justify-between px-4 py-2.5 border-b border-white/10 cursor-move select-none"
        >
          <div className="flex items-center gap-2 pointer-events-none">
            <Sparkles className="h-3.5 w-3.5 text-cyan-400" />
            <span className="text-xs font-semibold tracking-widest text-white">NOVA</span>
            <span className="text-[10px] uppercase tracking-wider text-cyan-300 bg-cyan-500/10 border border-cyan-400/25 rounded px-1.5 py-0.5">
              {novaState}
            </span>
          </div>

          <div className="flex items-center gap-1.5">
            <button
              type="button"
              onClick={onOpenDashboard}
              className="inline-flex items-center gap-1 rounded-lg bg-white/5 hover:bg-white/10 border border-white/10 px-2 py-1 text-[10px] text-slate-200 transition"
              title="Open Full Dashboard"
            >
              <Maximize2 className="h-3 w-3 text-cyan-400" />
              Dashboard
            </button>
            <button
              type="button"
              onClick={onHide}
              className="p-1 rounded-lg bg-white/5 hover:bg-white/10 border border-white/10 text-slate-300 transition"
              title="Sleep to Background (Esc)"
            >
              <Minus className="h-3.5 w-3.5" />
            </button>
          </div>
        </header>

        {/* Central Orb + Waveform */}
        <div className="flex-1 flex flex-col items-center justify-center px-4 py-2 gap-2.5 overflow-y-auto">
          <div className="flex items-center justify-center gap-3">
            <div className="flex items-center gap-1 h-10">
              {WAVE_BARS.slice(0, 6).map((h, i) => (
                <span
                  key={i}
                  className={`w-1 rounded-full bg-cyan-400/75 transition-all duration-300 ${
                    isAnimating ? "animate-pulse" : "opacity-40"
                  }`}
                  style={{ height: `${isAnimating ? h : Math.max(8, h * 0.35)}%` }}
                />
              ))}
            </div>

            <NovaOrb state={novaState} size="md" />

            <div className="flex items-center gap-1 h-10">
              {WAVE_BARS.slice(6).map((h, i) => (
                <span
                  key={i}
                  className={`w-1 rounded-full bg-cyan-400/75 transition-all duration-300 ${
                    isAnimating ? "animate-pulse" : "opacity-40"
                  }`}
                  style={{ height: `${isAnimating ? h : Math.max(8, h * 0.35)}%` }}
                />
              ))}
            </div>
          </div>

          <p className="text-xs text-center text-slate-200 max-w-[92%] line-clamp-2">
            {lastReply || 'Hey Nova...'}
          </p>

          {pending && <ConfirmationCard pending={pending} onDecision={onConfirm} />}
        </div>

        {/* Quick Icons + Input Bar */}
        <footer className="px-3.5 py-2.5 border-t border-white/10 bg-black/25 space-y-2">
          <div className="flex items-center justify-between gap-1.5">
            <div className="flex items-center gap-1.5">
              <button
                type="button"
                onClick={onOpenDashboard}
                className="p-2 rounded-lg bg-white/5 hover:bg-white/10 border border-white/10 text-slate-300 transition"
                title="Open Dashboard"
              >
                <LayoutGrid className="h-3.5 w-3.5" />
              </button>
              <button
                type="button"
                onClick={() => onSend("Search my recent files")}
                className="p-2 rounded-lg bg-white/5 hover:bg-white/10 border border-white/10 text-slate-300 transition"
                title="Search Files"
              >
                <FolderSearch className="h-3.5 w-3.5" />
              </button>
              <button
                type="button"
                onClick={() => onSend("Capture screenshot")}
                className="p-2 rounded-lg bg-white/5 hover:bg-white/10 border border-white/10 text-slate-300 transition"
                title="Capture Screenshot"
              >
                <Camera className="h-3.5 w-3.5" />
              </button>
              <button
                type="button"
                onClick={() => onSend("Check system health")}
                className="p-2 rounded-lg bg-white/5 hover:bg-white/10 border border-white/10 text-slate-300 transition"
                title="System Health"
              >
                <Activity className="h-3.5 w-3.5" />
              </button>
            </div>

            <button
              type="button"
              onClick={onToggleMic}
              className={`p-2 rounded-full border transition ${
                micActive
                  ? "bg-cyan-500/25 border-cyan-400/50 text-cyan-300 shadow-[0_0_12px_rgba(34,211,238,0.4)]"
                  : "bg-white/5 border-white/10 text-slate-400 hover:text-white"
              }`}
              title='Toggle "Hey Nova" Mic'
            >
              {micActive ? <Mic className="h-4 w-4" /> : <MicOff className="h-4 w-4" />}
            </button>
          </div>

          <form
            onSubmit={(e) => {
              e.preventDefault();
              onSend(input);
            }}
            className="flex items-center gap-2"
          >
            <input
              type="text"
              value={input}
              onChange={(e) => onInputChange(e.target.value)}
              placeholder='Ask Nova or say "Hey Nova"...'
              className="flex-1 rounded-xl bg-white/5 border border-white/10 px-3 py-1.5 text-xs text-white placeholder:text-slate-500 focus:outline-none focus:border-cyan-400/50"
            />
            <button
              type="submit"
              className="p-1.5 rounded-xl bg-cyan-500 hover:bg-cyan-400 text-slate-950 transition"
              title="Send"
            >
              <Send className="h-3.5 w-3.5" />
            </button>
          </form>
        </footer>
      </div>
    </div>
  );
};
