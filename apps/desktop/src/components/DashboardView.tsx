import React, { useEffect, useRef, useState } from "react";
import {
  Activity,
  AppWindow,
  ArrowRight,
  Battery,
  Bell,
  Calendar,
  Camera,
  CheckCircle2,
  Cpu,
  Database,
  FolderSearch,
  HardDrive,
  History,
  Home,
  Laptop,
  Layers,
  MessageSquare,
  Mic,
  MicOff,
  Minimize2,
  Minus,
  Play,
  Plug,
  Power,
  QrCode,
  Search,
  Send,
  Settings,
  Sparkles,
  Square,
  Volume2,
  VolumeX,
  Wifi,
  Workflow,
  Wrench,
} from "lucide-react";
import { NovaCharacter, PersonaType } from "./NovaCharacter";
import { NovaState } from "./NovaOrb";
import { SystemStats } from "./SystemTelemetry";
import { ConfirmationCard, PendingConfirmation } from "./ConfirmationCard";
import { VoiceConfig, VoicePreset } from "./VoiceSettings";

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  tools?: Array<{ tool: string; args: Record<string, unknown>; result: Record<string, unknown> }>;
}

interface DashboardViewProps {
  novaState: NovaState;
  connected: boolean;
  stats: SystemStats | null;
  messages: ChatMessage[];
  liveTranscript?: string;
  pending: PendingConfirmation | null;
  input: string;
  micActive: boolean;
  ttsEnabled: boolean;
  persona: PersonaType;
  audioLevel?: number;
  voices: VoicePreset[];
  voiceConfig: VoiceConfig;
  detectedPitchHz: number | null;
  pairingUri: string;
  onPersonaChange: (p: PersonaType) => void;
  onVoiceChange: (next: VoiceConfig) => void;
  onPreviewVoice: () => void;
  onInputChange: (val: string) => void;
  onSend: (text: string) => void;
  onToggleMic: () => void;
  onToggleTts: () => void;
  onSwitchToSpotlight: () => void;
  onStopSpeaking: () => void;
  onMinimize: () => void;
  onMaximize: () => void;
  onHide: () => void;
  onQuit: () => void;
  onConfirm: (actionId: string, approved: boolean) => void;
}

const NAV_ITEMS = [
  { id: "home", label: "Dashboard", icon: Home },
  { id: "chat", label: "Chat", icon: MessageSquare },
  { id: "tools", label: "Tools & Actions", icon: Wrench },
  { id: "workflows", label: "Workflows", icon: Workflow, badge: "New" },
  { id: "plugins", label: "Plugins (Skills)", icon: Plug },
  { id: "memory", label: "Memory & Notes", icon: Database },
  { id: "history", label: "History & Logs", icon: History },
  { id: "devices", label: "Devices & Remote", icon: Laptop },
  { id: "models", label: "Models & API", icon: Layers },
  { id: "settings", label: "Settings", icon: Settings },
] as const;

const STATES_STRIP: Array<{ id: NovaState; label: string; sub: string }> = [
  { id: "idle", label: "Idle", sub: "Ready" },
  { id: "listening", label: "Listening", sub: '"Hey Nova"' },
  { id: "thinking", label: "Thinking", sub: "Processing..." },
  { id: "speaking", label: "Speaking", sub: "Responding..." },
];

export const DashboardView: React.FC<DashboardViewProps> = ({
  novaState,
  connected,
  stats,
  messages,
  liveTranscript = "",
  pending,
  input,
  micActive,
  ttsEnabled,
  persona,
  audioLevel = 0,
  voices,
  voiceConfig,
  detectedPitchHz,
  pairingUri,
  onPersonaChange,
  onVoiceChange,
  onPreviewVoice,
  onInputChange,
  onSend,
  onToggleMic,
  onToggleTts,
  onSwitchToSpotlight,
  onStopSpeaking,
  onMinimize,
  onMaximize,
  onHide,
  onQuit,
  onConfirm,
}) => {
  const [activeNav, setActiveNav] = useState<string>("home");
  const [cpuHistory, setCpuHistory] = useState<number[]>([18, 22, 19, 25, 21, 18]);
  const chatEndRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, pending, liveTranscript]);
  const [plugins, setPlugins] = useState<Record<string, boolean>>({
    "Browser Automation": true,
    "File Organizer": true,
    "Email & Calendar": true,
    "Screen Vision": true,
    "AI Workflows": true,
  });

  React.useEffect(() => {
    if (stats?.cpu_percent !== undefined) {
      setCpuHistory((prev) => [...prev.slice(-7), stats.cpu_percent]);
    }
  }, [stats?.cpu_percent]);

  const sparkPoints = cpuHistory
    .map((val, idx) => {
      const x = (idx / Math.max(1, cpuHistory.length - 1)) * 60;
      const y = 13 - Math.min(100, Math.max(0, val)) * 0.11;
      return `${x.toFixed(1)},${y.toFixed(1)}`;
    })
    .join(" ");

  const recentTools = messages
    .flatMap((m) => m.tools ?? [])
    .slice(-3)
    .reverse();

  return (
    <div className="h-full w-full">
      <div className="nova-glass w-full h-full rounded-2xl flex overflow-hidden text-slate-100">
        {/* Left Navigation Sidebar */}
        <aside className="w-52 shrink-0 border-r border-white/10 bg-[#060a12]/85 flex flex-col justify-between p-3.5">
          <div className="space-y-3">
            <div className="flex items-center gap-1.5 px-1">
              <button
                type="button"
                onClick={onHide}
                className="h-3 w-3 rounded-full bg-rose-500/85 hover:bg-rose-400 transition"
                title="Close to Background (Esc)"
              />
              <button
                type="button"
                onClick={onMinimize}
                className="h-3 w-3 rounded-full bg-amber-400/85 hover:bg-amber-300 transition"
                title="Minimize Window"
              />
              <button
                type="button"
                onClick={onMaximize}
                className="h-3 w-3 rounded-full bg-emerald-500/85 hover:bg-emerald-400 transition"
                title="Maximize / Restore Window"
              />
            </div>

            <div data-tauri-drag-region className="flex items-center gap-2.5 px-1 cursor-move">
              <div className="h-8 w-8 rounded-xl bg-cyan-500/15 border border-cyan-400/35 flex items-center justify-center shadow-[0_0_16px_rgba(34,211,238,0.25)]">
                <Sparkles className="h-4 w-4 text-cyan-400" />
              </div>
              <div className="pointer-events-none">
                <div className="text-sm font-bold tracking-wider text-white">NOVA</div>
                <div className="text-[10px] text-slate-400">AI Desktop Assistant</div>
              </div>
            </div>

            <nav className="space-y-0.5">
              {NAV_ITEMS.map((item) => {
                const Icon = item.icon;
                const active = activeNav === item.id;
                return (
                  <button
                    key={item.id}
                    type="button"
                    onClick={() => setActiveNav(item.id)}
                    className={`w-full flex items-center justify-between px-3 py-1.5 rounded-xl text-xs font-medium transition ${
                      active
                        ? "bg-gradient-to-r from-cyan-500/20 to-sky-500/5 border border-cyan-400/35 text-cyan-200 shadow-[0_0_14px_rgba(34,211,238,0.12)]"
                        : "text-slate-400 hover:text-white hover:bg-white/5 border border-transparent"
                    }`}
                  >
                    <span className="flex items-center gap-2.5 truncate">
                      <Icon className="h-3.5 w-3.5 shrink-0" />
                      <span className="truncate">{item.label}</span>
                    </span>
                    {"badge" in item && item.badge && (
                      <span className="text-[9px] font-semibold bg-cyan-500/20 text-cyan-300 border border-cyan-400/30 rounded-full px-1.5 py-0.5">
                        {item.badge}
                      </span>
                    )}
                  </button>
                );
              })}
            </nav>
          </div>

          <div className="rounded-xl p-3 space-y-1 bg-gradient-to-br from-cyan-500/15 via-slate-900/80 to-indigo-500/15 border border-cyan-400/25">
            <div className="flex items-center justify-between text-[11px] font-semibold text-white">
              <span>NOVA Pro</span>
              <span className="h-2 w-2 rounded-full bg-emerald-400 shadow-[0_0_8px_#34d399]" />
            </div>
            <p className="text-[10px] text-slate-300">Unlimited Access</p>
          </div>
        </aside>

        {/* Main Content Area */}
        <div className="flex-1 flex flex-col min-w-0">
          {/* Top Bar */}
          <header
            data-tauri-drag-region
            className="flex items-center justify-between gap-3 px-4 py-2.5 border-b border-white/10"
          >
            <div className="flex items-center gap-2 flex-1 max-w-md bg-white/5 border border-white/10 rounded-xl px-3 py-1.5">
              <Search className="h-3.5 w-3.5 text-slate-400" />
              <input
                type="text"
                value={input}
                onChange={(e) => onInputChange(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter") onSend(input);
                }}
                placeholder="Ask Nova anything, search files, or run a command..."
                className="flex-1 bg-transparent text-xs text-white placeholder:text-slate-500 focus:outline-none"
              />
              <span className="text-[10px] font-mono text-slate-400 bg-white/5 border border-white/10 rounded px-1.5 py-0.5">
                {stats?.os_name === "Windows" ? "Ctrl+Shift+Space" : "Cmd+Shift+Space"}
              </span>
            </div>

            <div className="flex items-center gap-2">
              {novaState === "speaking" && (
                <button
                  type="button"
                  onClick={onStopSpeaking}
                  className="inline-flex items-center gap-1 rounded-lg bg-rose-500/20 hover:bg-rose-500/30 border border-rose-400/40 px-2 py-1.5 text-[11px] text-rose-200 transition"
                  title="Stop Nova Speaking"
                >
                  <Square className="h-3 w-3 fill-current" />
                  Stop
                </button>
              )}
              <button
                type="button"
                onClick={onSwitchToSpotlight}
                className="inline-flex items-center gap-1.5 rounded-lg bg-white/5 hover:bg-white/10 border border-white/10 px-2.5 py-1.5 text-[11px] text-slate-200 transition"
                title="Switch to Compact Spotlight HUD"
              >
                <Minimize2 className="h-3.5 w-3.5 text-cyan-400" />
                Spotlight
              </button>
              <button
                type="button"
                onClick={onToggleTts}
                className="p-1.5 rounded-lg bg-white/5 hover:bg-white/10 border border-white/10 text-slate-300 transition"
                title={ttsEnabled ? "Mute Voice" : "Unmute Voice"}
              >
                {ttsEnabled ? (
                  <Volume2 className="h-3.5 w-3.5 text-cyan-400" />
                ) : (
                  <VolumeX className="h-3.5 w-3.5" />
                )}
              </button>
              <button
                type="button"
                className="p-1.5 rounded-lg bg-white/5 border border-white/10 text-slate-300"
                title="Notifications"
              >
                <Bell className="h-3.5 w-3.5" />
              </button>
              <div className="hidden sm:flex items-center gap-2 rounded-full bg-white/5 border border-white/10 pl-1.5 pr-2.5 py-1">
                <div className="h-5 w-5 rounded-full bg-cyan-500/25 border border-cyan-400/40 flex items-center justify-center text-[10px] font-bold text-cyan-200">
                  A
                </div>
                <div className="leading-tight">
                  <div className="text-[11px] text-slate-200 font-medium">Aneeq Zia</div>
                </div>
              </div>
              <button
                type="button"
                onClick={onHide}
                className="p-1.5 rounded-lg bg-white/5 hover:bg-white/10 border border-white/10 text-slate-300 transition"
                title="Hide to Background (Esc)"
              >
                <Minus className="h-3.5 w-3.5" />
              </button>
              <button
                type="button"
                onClick={onQuit}
                className="p-1.5 rounded-lg bg-rose-500/15 hover:bg-rose-500/30 border border-rose-400/30 text-rose-300 transition"
                title="Exit Nova Completely"
              >
                <Power className="h-3.5 w-3.5" />
              </button>
            </div>
          </header>

          {/* Center Grid + Right Rail */}
          <div className="flex-1 grid grid-cols-12 gap-3 p-3.5 overflow-hidden">
            {/* Center Column */}
            <div className="col-span-8 flex flex-col gap-3 min-h-0">
              {/* Hero Card with Atmospheric Cyan Plasma Wave & Animated 3D Character */}
              <div className="nova-card rounded-2xl px-5 py-2 flex items-center justify-between relative overflow-hidden bg-gradient-to-r from-[#07111e]/95 via-[#0a1e33]/90 to-[#082c3f]/65 border-cyan-400/20">
                <svg
                  viewBox="0 0 600 120"
                  preserveAspectRatio="none"
                  className="absolute inset-0 w-full h-full opacity-35 pointer-events-none"
                >
                  <path
                    d="M0,85 C150,25 320,120 600,45 L600,120 L0,120 Z"
                    fill="url(#heroWave)"
                  />
                  <defs>
                    <linearGradient id="heroWave" x1="0" y1="0" x2="1" y2="0">
                      <stop offset="0%" stopColor="#0891b2" stopOpacity="0.1" />
                      <stop offset="60%" stopColor="#22d3ee" stopOpacity="0.45" />
                      <stop offset="100%" stopColor="#38bdf8" stopOpacity="0.15" />
                    </linearGradient>
                  </defs>
                </svg>
                <div className="space-y-1.5 z-10 py-2">
                  <div className="text-[10px] uppercase tracking-widest text-cyan-400 font-semibold">
                    Welcome to Nova
                  </div>
                  <h1 className="text-xl font-semibold text-white">Good Evening, Aneeq 👋</h1>
                  <p className="text-xs text-slate-300">
                    I&apos;m Nova — your intelligent desktop assistant for macOS and Windows.
                  </p>
                  <div className="flex flex-wrap gap-1.5 pt-1">
                    {["Control OS", "Automate Tasks", "Analyze Screen", "Get Things Done"].map(
                      (tag) => (
                        <span
                          key={tag}
                          className="rounded-full bg-white/5 border border-white/10 px-2.5 py-0.5 text-[10px] text-slate-200"
                        >
                          {tag}
                        </span>
                      )
                    )}
                  </div>
                </div>
                <NovaCharacter persona={persona} state={novaState} size="lg" audioLevel={audioLevel} />
              </div>

              {/* 6-Card Live System Telemetry Strip */}
              <div className="grid grid-cols-6 gap-2">
                <div className="nova-card rounded-xl p-2.5 flex flex-col justify-between">
                  <div className="text-[10px] text-slate-400">Platform</div>
                  <div className="text-xs font-semibold text-white mt-1 truncate">
                    {stats?.os_name ?? "macOS"}
                  </div>
                </div>

                <div className="nova-card rounded-xl p-2.5">
                  <div className="flex items-center gap-1 text-[10px] text-slate-400">
                    <Cpu className="h-3 w-3 text-cyan-400" />
                    CPU
                  </div>
                  <div className="text-xs font-semibold text-white mt-1">
                    {stats ? `${stats.cpu_percent.toFixed(0)}%` : "--"}
                  </div>
                  <svg viewBox="0 0 60 14" className="w-full h-3 mt-1">
                    <polyline
                      fill="none"
                      stroke="#22d3ee"
                      strokeWidth="1.5"
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      points={sparkPoints}
                    />
                  </svg>
                </div>

                <div className="nova-card rounded-xl p-2.5">
                  <div className="flex items-center gap-1 text-[10px] text-slate-400">
                    <HardDrive className="h-3 w-3 text-violet-400" />
                    RAM
                  </div>
                  <div className="text-xs font-semibold text-white mt-1">
                    {stats ? `${stats.memory_percent.toFixed(0)}%` : "--"}
                  </div>
                  <div className="h-1 w-full rounded-full bg-white/10 mt-1.5 overflow-hidden">
                    <div
                      className="h-full bg-cyan-400 rounded-full"
                      style={{ width: `${stats?.memory_percent ?? 0}%` }}
                    />
                  </div>
                </div>

                <div className="nova-card rounded-xl p-2.5">
                  <div className="flex items-center gap-1 text-[10px] text-slate-400">
                    <Database className="h-3 w-3 text-sky-400" />
                    Disk
                  </div>
                  <div className="text-xs font-semibold text-white mt-1">
                    {stats ? `${stats.disk_percent.toFixed(0)}%` : "--"}
                  </div>
                  <div className="h-1 w-full rounded-full bg-white/10 mt-1.5 overflow-hidden">
                    <div
                      className="h-full bg-sky-400 rounded-full"
                      style={{ width: `${stats?.disk_percent ?? 0}%` }}
                    />
                  </div>
                </div>

                <div className="nova-card rounded-xl p-2.5">
                  <div className="flex items-center gap-1 text-[10px] text-slate-400">
                    <Battery className="h-3 w-3 text-emerald-400" />
                    Battery
                  </div>
                  <div className="text-xs font-semibold text-white mt-1">
                    {stats?.battery_percent !== null && stats?.battery_percent !== undefined
                      ? `${stats.battery_percent.toFixed(0)}%`
                      : "AC"}
                  </div>
                  <div className="h-1 w-full rounded-full bg-white/10 mt-1.5 overflow-hidden">
                    <div
                      className="h-full bg-emerald-400 rounded-full"
                      style={{ width: `${stats?.battery_percent ?? 100}%` }}
                    />
                  </div>
                </div>

                <div className="nova-card rounded-xl p-2.5 flex flex-col justify-between">
                  <div className="flex items-center gap-1 text-[10px] text-slate-400">
                    <Wifi className="h-3 w-3 text-emerald-400" />
                    Network
                  </div>
                  <div
                    className={`text-xs font-semibold mt-1 ${
                      connected ? "text-emerald-400" : "text-rose-400"
                    }`}
                  >
                    {connected ? "Online" : "Offline"}
                  </div>
                </div>
              </div>

              {/* Chat & Tool Execution Stream (or Remote Pairing when Devices selected) */}
              {activeNav === "devices" ? (
                <div className="nova-card rounded-2xl flex-1 p-5 flex items-center justify-between gap-6">
                  <div className="space-y-2 max-w-sm">
                    <div className="text-sm font-semibold text-white">Remote Mobile Pairing</div>
                    <p className="text-xs text-slate-300">
                      Open the Nova Mobile Remote PWA on your phone and pair using this token or URI:
                    </p>
                    <div className="rounded-xl bg-black/40 border border-white/10 p-2.5 font-mono text-[11px] text-cyan-300 break-all">
                      {pairingUri || "http://127.0.0.1:8765"}
                    </div>
                  </div>
                  <div className="h-28 w-28 rounded-2xl bg-white/5 border border-cyan-400/30 flex items-center justify-center shrink-0">
                    <QrCode className="h-16 w-16 text-cyan-300" />
                  </div>
                </div>
              ) : (
                <div className="nova-card rounded-2xl flex-1 flex flex-col min-h-0 overflow-hidden">
                  <div className="flex-1 overflow-y-auto p-3.5 space-y-2.5">
                    {messages.length === 0 ? (
                      <div className="h-full flex items-center justify-center text-xs text-slate-400">
                        Say &quot;Hey Nova&quot; or type a command below to start.
                      </div>
                    ) : (
                      messages.map((msg) => (
                        <div
                          key={msg.id}
                          className={`flex flex-col ${
                            msg.role === "user" ? "items-end" : "items-start"
                          }`}
                        >
                          <div
                            className={`max-w-[85%] rounded-2xl px-3.5 py-2 text-xs leading-relaxed ${
                              msg.role === "user"
                                ? "bg-cyan-500/20 border border-cyan-400/30 text-cyan-50"
                                : "bg-white/5 border border-white/10 text-slate-200"
                            }`}
                          >
                            {msg.content}
                            {msg.tools && msg.tools.length > 0 && (
                              <div className="mt-2 pt-2 border-t border-white/10 space-y-1">
                                {msg.tools.map((t, i) => (
                                  <div
                                    key={i}
                                    className="flex items-center gap-1.5 text-[11px] text-emerald-300 font-mono"
                                  >
                                    <CheckCircle2 className="h-3 w-3 shrink-0" />
                                    <span>{t.tool}</span>
                                  </div>
                                ))}
                              </div>
                            )}
                          </div>
                        </div>
                      ))
                    )}
                    {liveTranscript && (
                      <div className="flex flex-col items-end">
                        <div className="max-w-[85%] rounded-2xl px-3.5 py-2 text-xs leading-relaxed bg-emerald-500/15 border border-emerald-400/35 text-emerald-100 italic">
                          {liveTranscript}...
                        </div>
                      </div>
                    )}
                    {pending && <ConfirmationCard pending={pending} onDecision={onConfirm} />}
                    <div ref={chatEndRef} />
                  </div>

                  <form
                    onSubmit={(e) => {
                      e.preventDefault();
                      onSend(input);
                    }}
                    className="p-2.5 border-t border-white/10 bg-black/25 flex items-center gap-2"
                  >
                    <button
                      type="button"
                      onClick={onToggleMic}
                      className={`p-2 rounded-xl border transition ${
                        micActive
                          ? "bg-emerald-500/20 border-emerald-400/40 text-emerald-300"
                          : "bg-white/5 border-white/10 text-slate-400 hover:text-white"
                      }`}
                      title='Toggle "Hey Nova" Mic'
                    >
                      {micActive ? <Mic className="h-4 w-4" /> : <MicOff className="h-4 w-4" />}
                    </button>
                    <input
                      type="text"
                      value={input}
                      onChange={(e) => onInputChange(e.target.value)}
                      placeholder="Ask Nova anything..."
                      className="flex-1 rounded-xl bg-white/5 border border-white/10 px-3 py-2 text-xs text-white placeholder:text-slate-500 focus:outline-none focus:border-cyan-400/50"
                    />
                    <button
                      type="submit"
                      className="p-2 rounded-xl bg-cyan-500 hover:bg-cyan-400 text-slate-950 transition"
                      title="Send"
                    >
                      <Send className="h-4 w-4" />
                    </button>
                  </form>
                </div>
              )}
            </div>

            {/* Right Rail */}
            <div className="col-span-4 flex flex-col gap-2.5 min-h-0 overflow-y-auto pr-0.5">
              {/* Assistant Persona & Voice Card */}
              <div className="nova-card rounded-2xl p-3 space-y-2">
                <div className="text-xs font-semibold text-white">Assistant Persona</div>
                <div className="grid grid-cols-3 gap-1.5">
                  {(
                    [
                      { id: "male", label: "Male", img: "/avatars/nova_male.png" },
                      { id: "female", label: "Female", img: "/avatars/nova_female.png" },
                      { id: "bot", label: "Bot", img: "/avatars/nova_bot.png" },
                    ] as const
                  ).map((p) => {
                    const active = persona === p.id;
                    return (
                      <button
                        key={p.id}
                        type="button"
                        onClick={() => {
                          onPersonaChange(p.id);
                          onVoiceChange({
                            ...voiceConfig,
                            voice: p.id === "female" ? "en-US-AvaNeural" : "en-US-AndrewNeural",
                          });
                        }}
                        className={`flex items-center gap-1.5 rounded-xl px-2 py-1.5 text-[11px] border transition ${
                          active
                            ? "bg-cyan-500/20 border-cyan-400/50 text-white"
                            : "bg-white/5 border-white/10 text-slate-400 hover:text-white"
                        }`}
                      >
                        <img
                          src={p.img}
                          alt={p.label}
                          className="h-5 w-5 rounded-full object-cover"
                        />
                        <span>{p.label}</span>
                      </button>
                    );
                  })}
                </div>

                <div className="flex items-center gap-1.5">
                  <select
                    value={voiceConfig.voice}
                    onChange={(e) => onVoiceChange({ ...voiceConfig, voice: e.target.value })}
                    className="flex-1 bg-slate-900 border border-white/15 rounded-lg px-2 py-1.5 text-[11px] text-slate-200 focus:outline-none"
                  >
                    {voices.length === 0 ? (
                      <option value={voiceConfig.voice}>Andrew (Male)</option>
                    ) : (
                      voices.map((v) => (
                        <option key={v.id} value={v.id}>
                          {v.label} ({v.gender})
                        </option>
                      ))
                    )}
                  </select>
                  <button
                    type="button"
                    onClick={onPreviewVoice}
                    className="p-1.5 rounded-lg bg-cyan-500 hover:bg-cyan-400 text-slate-950 transition"
                    title="Preview Voice"
                  >
                    <Play className="h-3.5 w-3.5" />
                  </button>
                </div>

                <label className="block space-y-0.5 text-[10px]">
                  <div className="flex justify-between text-slate-400">
                    <span>Voice Pitch</span>
                    <span className="text-cyan-300 font-mono">
                      {voiceConfig.pitchHz >= 0 ? `+${voiceConfig.pitchHz}` : voiceConfig.pitchHz}Hz
                    </span>
                  </div>
                  <input
                    type="range"
                    min={-25}
                    max={25}
                    value={voiceConfig.pitchHz}
                    onChange={(e) =>
                      onVoiceChange({ ...voiceConfig, pitchHz: Number(e.target.value) })
                    }
                    className="w-full accent-cyan-400"
                  />
                </label>

                {detectedPitchHz && (
                  <div className="text-[10px] text-cyan-300/90">
                    Mic pitch: {detectedPitchHz} Hz
                  </div>
                )}
              </div>

              {/* Quick Tools */}
              <div className="nova-card rounded-2xl p-3 space-y-2">
                <div className="text-xs font-semibold text-white">Quick Tools</div>
                <div className="grid grid-cols-3 gap-1.5">
                  {[
                    { label: "Open App", cmd: "List running apps", icon: AppWindow },
                    { label: "Search Files", cmd: "Search my recent files", icon: FolderSearch },
                    { label: "Screenshot", cmd: "Capture screenshot", icon: Camera },
                    { label: "Set Volume", cmd: "Set volume to 50%", icon: Volume2 },
                    { label: "System Health", cmd: "Check system health", icon: Activity },
                    { label: "All Tools", cmd: "What tools do you have?", icon: Wrench },
                  ].map((tool) => {
                    const Icon = tool.icon;
                    return (
                      <button
                        key={tool.label}
                        type="button"
                        onClick={() => onSend(tool.cmd)}
                        className="flex flex-col items-center justify-center gap-1 rounded-xl bg-white/5 hover:bg-white/10 border border-white/10 p-2 text-[10px] text-slate-200 transition"
                      >
                        <Icon className="h-3.5 w-3.5 text-cyan-400" />
                        <span className="truncate w-full text-center">{tool.label}</span>
                      </button>
                    );
                  })}
                </div>
              </div>

              {/* Today's Summary & Upcoming */}
              <div className="nova-card rounded-2xl p-3 flex items-center justify-between">
                <div className="space-y-0.5 text-[11px]">
                  <div className="text-xs font-semibold text-white">Today&apos;s Summary</div>
                  <div className="text-emerald-300">{recentTools.length} Actions</div>
                  <div className="text-slate-400">0 Errors</div>
                </div>
                <div className="flex items-end gap-1 h-9">
                  {[40, 65, 50, 85, 70, 95].map((h, i) => (
                    <span
                      key={i}
                      className="w-1.5 rounded-t bg-cyan-400/80"
                      style={{ height: `${h}%` }}
                    />
                  ))}
                </div>
              </div>

              <div className="nova-card rounded-2xl p-2.5 flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <Calendar className="h-4 w-4 text-cyan-400 shrink-0" />
                  <div className="text-[11px]">
                    <div className="text-white font-medium">Recent Activity</div>
                    <div className="text-[10px] text-slate-400">
                      {recentTools[0]?.tool ?? "Ready for commands"}
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>

          {/* Bottom Strip: Assistant States + Skills Hub */}
          <footer className="px-4 py-2 border-t border-white/10 bg-black/30 flex items-center justify-between gap-4">
            <div className="flex items-center gap-1.5">
              <span className="text-[10px] uppercase tracking-wider text-slate-400 mr-1">
                States
              </span>
              {STATES_STRIP.map((s, idx) => {
                const active = novaState === s.id;
                return (
                  <React.Fragment key={s.id}>
                    <span
                      className={`rounded-full px-2.5 py-0.5 text-[10px] border transition ${
                        active
                          ? "bg-cyan-500/20 border-cyan-400/50 text-cyan-200 font-medium"
                          : "bg-white/5 border-white/10 text-slate-500"
                      }`}
                    >
                      {s.label}
                    </span>
                    {idx < STATES_STRIP.length - 1 && (
                      <ArrowRight className="h-3 w-3 text-slate-600" />
                    )}
                  </React.Fragment>
                );
              })}
            </div>

            <div className="flex items-center gap-1.5 overflow-x-auto">
              {Object.entries(plugins).map(([name, enabled]) => (
                <button
                  key={name}
                  type="button"
                  onClick={() => setPlugins((prev) => ({ ...prev, [name]: !prev[name] }))}
                  className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[10px] border transition shrink-0 ${
                    enabled
                      ? "bg-emerald-500/15 border-emerald-400/35 text-emerald-200"
                      : "bg-white/5 border-white/10 text-slate-500"
                  }`}
                >
                  <span
                    className={`h-1.5 w-1.5 rounded-full ${
                      enabled ? "bg-emerald-400" : "bg-slate-600"
                    }`}
                  />
                  {name}
                </button>
              ))}
            </div>
          </footer>
        </div>
      </div>
    </div>
  );
};
