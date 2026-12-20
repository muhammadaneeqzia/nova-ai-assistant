import React from "react";
import {
  Activity,
  Camera,
  FolderSearch,
  LayoutGrid,
  Mic,
  MicOff,
  Minus,
  Search,
  Send,
  Settings,
  X,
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

const LEFT_WAVE = [18, 32, 48, 28, 62, 42, 74, 36];
const RIGHT_WAVE = [36, 74, 42, 62, 28, 48, 32, 18];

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
    <div className="h-full w-full flex items-center justify-center">
      <div className="nova-glass w-full h-full rounded-2xl flex flex-col justify-between overflow-hidden">
        {/* Top Bar matching wireframe */}
        <header
          data-tauri-drag-region
          className="flex items-center justify-between px-4 py-2.5 cursor-move select-none"
        >
          <button
            type="button"
            onClick={onOpenDashboard}
            className="p-1.5 rounded-lg bg-white/5 hover:bg-white/10 border border-white/10 text-slate-300 transition"
            title="Open Full Dashboard & Settings"
          >
            <Settings className="h-3.5 w-3.5" />
          </button>

          <span className="text-[10px] uppercase tracking-widest text-cyan-300 bg-cyan-500/10 border border-cyan-400/25 rounded-full px-2.5 py-0.5 pointer-events-none">
            {novaState}
          </span>

          <div className="flex items-center gap-1.5">
            <button
              type="button"
              onClick={onHide}
              className="p-1.5 rounded-lg bg-white/5 hover:bg-white/10 border border-white/10 text-slate-300 transition"
              title="Minimize to Background (Esc)"
            >
              <Minus className="h-3.5 w-3.5" />
            </button>
            <button
              type="button"
              onClick={onHide}
              className="p-1.5 rounded-lg bg-white/5 hover:bg-white/10 border border-white/10 text-slate-300 transition"
              title="Hide (Esc)"
            >
              <X className="h-3.5 w-3.5" />
            </button>
          </div>
        </header>

        {/* Central Glowing Orb + Symmetric Cyan Waveforms */}
        <div className="flex-1 flex flex-col items-center justify-center px-5 py-1 gap-3 overflow-y-auto">
          <div className="flex items-center justify-center gap-3 w-full">
            <div className="flex items-center gap-1 h-12">
              {LEFT_WAVE.map((h, i) => (
                <span
                  key={i}
                  className={`w-1 rounded-full bg-gradient-to-t from-cyan-500/40 to-cyan-300 transition-all duration-300 ${
                    isAnimating ? "animate-pulse" : "opacity-45"
                  }`}
                  style={{ height: `${isAnimating ? h : Math.max(12, h * 0.35)}%` }}
                />
              ))}
            </div>

            <div className="scale-125 mx-2">
              <NovaOrb state={novaState} size="md" />
            </div>

            <div className="flex items-center gap-1 h-12">
              {RIGHT_WAVE.map((h, i) => (
                <span
                  key={i}
                  className={`w-1 rounded-full bg-gradient-to-t from-cyan-500/40 to-cyan-300 transition-all duration-300 ${
                    isAnimating ? "animate-pulse" : "opacity-45"
                  }`}
                  style={{ height: `${isAnimating ? h : Math.max(12, h * 0.35)}%` }}
                />
              ))}
            </div>
          </div>

          <p className="text-sm font-medium text-center text-white/95 max-w-[92%] line-clamp-2">
            {lastReply || "Hey Nova..."}
          </p>

          {pending && <ConfirmationCard pending={pending} onDecision={onConfirm} />}
        </div>

        {/* Bottom 5-Icon Quick Bar + Glowing Mic + Compact Input */}
        <footer className="px-4 py-3 border-t border-white/10 bg-black/25 space-y-2.5">
          <div className="flex items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={onOpenDashboard}
                className="p-2 rounded-xl bg-white/5 hover:bg-white/10 border border-white/10 text-slate-300 transition"
                title="Open Dashboard"
              >
                <LayoutGrid className="h-4 w-4" />
              </button>
              <button
                type="button"
                onClick={() => onSend("What can you do?")}
                className="p-2 rounded-xl bg-white/5 hover:bg-white/10 border border-white/10 text-slate-300 transition"
                title="Capabilities"
              >
                <Search className="h-4 w-4" />
              </button>
              <button
                type="button"
                onClick={() => onSend("Capture screenshot")}
                className="p-2 rounded-xl bg-white/5 hover:bg-white/10 border border-white/10 text-slate-300 transition"
                title="Capture Screenshot"
              >
                <Camera className="h-4 w-4" />
              </button>
              <button
                type="button"
                onClick={() => onSend("Check system health")}
                className="p-2 rounded-xl bg-white/5 hover:bg-white/10 border border-white/10 text-slate-300 transition"
                title="System Health"
              >
                <Activity className="h-4 w-4" />
              </button>
              <button
                type="button"
                onClick={() => onSend("Search my recent files")}
                className="p-2 rounded-xl bg-white/5 hover:bg-white/10 border border-white/10 text-slate-300 transition"
                title="Search Files"
              >
                <FolderSearch className="h-4 w-4" />
              </button>
            </div>

            <button
              type="button"
              onClick={onToggleMic}
              className={`p-2.5 rounded-full border transition ${
                micActive
                  ? "bg-cyan-500/25 border-cyan-400/70 text-cyan-200 shadow-[0_0_18px_rgba(34,211,238,0.5)]"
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
