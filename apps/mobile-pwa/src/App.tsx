import { useEffect, useState } from "react";
import {
  Activity,
  AppWindow,
  CheckCircle2,
  FolderSearch,
  Home,
  Laptop,
  Mic,
  Monitor,
  Send,
  Settings,
  ShieldCheck,
  Sparkles,
} from "lucide-react";

interface RemoteStats {
  os_name: string;
  cpu_percent: number;
  memory_percent: number;
  disk_percent: number;
  battery_percent: number | null;
}

export function App() {
  const [host, setHost] = useState("http://127.0.0.1:8765");
  const [token, setToken] = useState("");
  const [tab, setTab] = useState<"home" | "activity" | "devices" | "settings">("home");
  const [connected, setConnected] = useState(false);
  const [stats, setStats] = useState<RemoteStats | null>(null);
  const [command, setCommand] = useState("");
  const [reply, setReply] = useState("Control your PC from anywhere.");
  const [logs, setLogs] = useState<string[]>([]);

  const authHeaders = (): Record<string, string> =>
    token ? { Authorization: `Bearer ${token}`, "Content-Type": "application/json" } : { "Content-Type": "application/json" };

  useEffect(() => {
    const check = async () => {
      try {
        const res = await fetch(`${host}/api/system/stats`, { headers: authHeaders() });
        if (res.ok) {
          setStats(await res.json());
          setConnected(true);
        } else {
          setConnected(false);
        }
      } catch {
        setConnected(false);
      }
    };
    check();
    const t = setInterval(check, 10000);
    return () => clearInterval(t);
  }, [host, token]);

  const sendCommand = async (text: string) => {
    const trimmed = text.trim();
    if (!trimmed) return;
    setCommand("");
    setReply("Sending to PC...");
    try {
      const res = await fetch(`${host}/api/chat`, {
        method: "POST",
        headers: authHeaders(),
        body: JSON.stringify({ message: trimmed, session_id: "mobile" }),
      });
      const data = await res.json();
      setReply(data.reply ?? "Executed.");
      setLogs((prev) => [`${trimmed} -> ${data.reply ?? "OK"}`, ...prev.slice(0, 15)]);
    } catch {
      setReply("Cannot reach Nova PC host.");
    }
  };

  return (
    <div className="min-h-screen max-w-md mx-auto bg-[#060a12] flex flex-col justify-between border-x border-white/10">
      {/* Top Bar */}
      <header className="flex items-center justify-between px-4 py-3.5 border-b border-white/10">
        <div className="flex items-center gap-2">
          <Sparkles className="h-4 w-4 text-cyan-400" />
          <div>
            <div className="text-sm font-bold tracking-wider text-white">NOVA</div>
            <div className="text-[10px] text-slate-400">Remote Control</div>
          </div>
        </div>
        <span
          className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-[11px] border ${
            connected
              ? "bg-emerald-500/15 border-emerald-400/35 text-emerald-300"
              : "bg-rose-500/15 border-rose-400/35 text-rose-300"
          }`}
        >
          <span className={`h-1.5 w-1.5 rounded-full ${connected ? "bg-emerald-400" : "bg-rose-400"}`} />
          {connected ? "Connected" : "Offline"}
        </span>
      </header>

      {/* Main Content */}
      <main className="flex-1 p-4 space-y-4 overflow-y-auto">
        {tab === "home" && (
          <>
            <div className="rounded-2xl bg-gradient-to-b from-cyan-950/35 to-slate-900/60 border border-white/10 p-4 text-center space-y-2">
              <div className="mx-auto w-20 h-20 rounded-full bg-cyan-500/15 border border-cyan-400/40 flex items-center justify-center shadow-[0_0_24px_rgba(34,211,238,0.25)]">
                <Sparkles className="h-8 w-8 text-cyan-300" />
              </div>
              <p className="text-sm font-medium text-white">{reply}</p>
              {stats && (
                <div className="flex justify-center gap-3 text-[11px] text-cyan-300 font-mono">
                  <span>CPU {stats.cpu_percent.toFixed(0)}%</span>
                  <span>RAM {stats.memory_percent.toFixed(0)}%</span>
                  <span>Disk {stats.disk_percent.toFixed(0)}%</span>
                </div>
              )}
            </div>

            <div className="grid grid-cols-2 gap-2.5">
              {[
                { label: "Send Command", cmd: "Check system health", icon: Send },
                { label: "Voice Control", cmd: "List running apps", icon: Mic },
                { label: "Live Screen", cmd: "Capture screenshot", icon: Monitor },
                { label: "System Stats", cmd: "Check system health", icon: Activity },
                { label: "Approve Actions", cmd: "List running apps", icon: ShieldCheck },
                { label: "Files & Apps", cmd: "Search my recent files", icon: FolderSearch },
              ].map((tile) => {
                const Icon = tile.icon;
                return (
                  <button
                    key={tile.label}
                    type="button"
                    onClick={() => sendCommand(tile.cmd)}
                    className="rounded-2xl bg-white/5 hover:bg-white/10 border border-white/10 p-4 flex flex-col items-center gap-2 text-xs text-slate-200 transition"
                  >
                    <Icon className="h-5 w-5 text-cyan-400" />
                    <span>{tile.label}</span>
                  </button>
                );
              })}
            </div>

            <form
              onSubmit={(e) => {
                e.preventDefault();
                sendCommand(command);
              }}
              className="flex items-center gap-2 pt-1"
            >
              <input
                type="text"
                value={command}
                onChange={(e) => setCommand(e.target.value)}
                placeholder="Send remote command to PC..."
                className="flex-1 rounded-xl bg-white/5 border border-white/10 px-3 py-2.5 text-xs text-white placeholder:text-slate-500 focus:outline-none focus:border-cyan-400/50"
              />
              <button
                type="submit"
                className="p-2.5 rounded-xl bg-cyan-500 text-slate-950 font-medium"
              >
                <Send className="h-4 w-4" />
              </button>
            </form>
          </>
        )}

        {tab === "activity" && (
          <div className="space-y-2">
            <h2 className="text-xs font-semibold uppercase tracking-wider text-slate-400">
              Remote Activity
            </h2>
            {logs.length === 0 ? (
              <p className="text-xs text-slate-500">No remote commands sent yet.</p>
            ) : (
              logs.map((entry, idx) => (
                <div
                  key={idx}
                  className="rounded-xl bg-white/5 border border-white/10 p-3 text-xs flex items-center gap-2"
                >
                  <CheckCircle2 className="h-4 w-4 text-emerald-400 shrink-0" />
                  <span className="truncate">{entry}</span>
                </div>
              ))
            )}
          </div>
        )}

        {tab === "devices" && (
          <div className="rounded-2xl bg-white/5 border border-white/10 p-4 space-y-2 text-xs">
            <div className="flex items-center gap-2 font-semibold text-white">
              <Laptop className="h-4 w-4 text-cyan-400" />
              <span>Paired Desktop</span>
            </div>
            <div className="text-slate-300">Host: {host}</div>
            <div className="text-slate-400">OS: {stats?.os_name ?? "Unknown"}</div>
          </div>
        )}

        {tab === "settings" && (
          <div className="space-y-3 text-xs">
            <label className="block space-y-1">
              <span className="text-slate-400">PC Backend URL (Tailscale / Cloudflare / Local)</span>
              <input
                type="text"
                value={host}
                onChange={(e) => setHost(e.target.value)}
                className="w-full rounded-xl bg-white/5 border border-white/10 px-3 py-2 text-white"
              />
            </label>
            <label className="block space-y-1">
              <span className="text-slate-400">Pairing Bearer Token</span>
              <input
                type="password"
                value={token}
                onChange={(e) => setToken(e.target.value)}
                placeholder="Optional in local dev mode"
                className="w-full rounded-xl bg-white/5 border border-white/10 px-3 py-2 text-white"
              />
            </label>
          </div>
        )}
      </main>

      {/* Bottom Tab Bar */}
      <nav className="grid grid-cols-4 border-t border-white/10 bg-black/40 py-2">
        {[
          { id: "home", label: "Home", icon: Home },
          { id: "activity", label: "Activity", icon: Activity },
          { id: "devices", label: "Devices", icon: AppWindow },
          { id: "settings", label: "Settings", icon: Settings },
        ].map((item) => {
          const Icon = item.icon;
          const active = tab === item.id;
          return (
            <button
              key={item.id}
              type="button"
              onClick={() => setTab(item.id as typeof tab)}
              className={`flex flex-col items-center gap-1 text-[10px] ${
                active ? "text-cyan-400" : "text-slate-500"
              }`}
            >
              <Icon className="h-4 w-4" />
              <span>{item.label}</span>
            </button>
          );
        })}
      </nav>
    </div>
  );
}

export default App;
