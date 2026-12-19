import { useCallback, useEffect, useRef, useState } from "react";
import { invoke } from "@tauri-apps/api/core";
import { NovaState } from "./components/NovaOrb";
import { PersonaType } from "./components/NovaCharacter";
import { SystemStats } from "./components/SystemTelemetry";
import { PendingConfirmation } from "./components/ConfirmationCard";
import { VoiceConfig, VoicePreset } from "./components/VoiceSettings";
import { SpotlightHud } from "./components/SpotlightHud";
import { ChatMessage, DashboardView } from "./components/DashboardView";

const API_BASE = "http://127.0.0.1:8765";
const WS_URL = "ws://127.0.0.1:8765/ws/chat";

async function showHud(): Promise<void> {
  try {
    await invoke("show_nova_hud");
  } catch {
    // Running outside Tauri
  }
}

async function hideHud(): Promise<void> {
  try {
    await invoke("hide_nova_hud");
  } catch {
    // Running outside Tauri
  }
}

async function switchTauriMode(mode: "spotlight" | "dashboard"): Promise<void> {
  try {
    await invoke("set_window_mode", { mode });
  } catch {
    // Running outside Tauri
  }
}

export function App() {
  const [viewMode, setViewMode] = useState<"spotlight" | "dashboard">("dashboard");
  const [novaState, setNovaState] = useState<NovaState>("idle");
  const [connected, setConnected] = useState(false);
  const [stats, setStats] = useState<SystemStats | null>(null);
  const [input, setInput] = useState("");
  const [micActive, setMicActive] = useState(true);
  const [ttsEnabled, setTtsEnabled] = useState(true);
  const [persona, setPersona] = useState<PersonaType>(() => {
    try {
      const saved = localStorage.getItem("nova_persona");
      if (saved === "male" || saved === "female" || saved === "bot") return saved;
    } catch {
      // ignore
    }
    return "male";
  });
  const [voices, setVoices] = useState<VoicePreset[]>([]);
  const [detectedPitchHz, setDetectedPitchHz] = useState<number | null>(null);
  const [pairingUri, setPairingUri] = useState<string>("");
  const [voiceConfig, setVoiceConfig] = useState<VoiceConfig>(() => {
    try {
      const saved = localStorage.getItem("nova_voice_config");
      if (saved) return JSON.parse(saved);
    } catch {
      // ignore
    }
    return { voice: "en-US-AndrewNeural", pitchHz: 0, ratePercent: 0 };
  });
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [pending, setPending] = useState<PendingConfirmation | null>(null);

  const wsRef = useRef<WebSocket | null>(null);
  const audioRef = useRef<HTMLAudioElement | null>(null);

  useEffect(() => {
    try {
      localStorage.setItem("nova_persona", persona);
    } catch {
      // ignore
    }
  }, [persona]);

  useEffect(() => {
    try {
      localStorage.setItem("nova_voice_config", JSON.stringify(voiceConfig));
    } catch {
      // ignore
    }
    fetch(`${API_BASE}/api/voice/config`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        voice: voiceConfig.voice,
        pitch_hz: voiceConfig.pitchHz,
        rate_percent: voiceConfig.ratePercent,
        tts_enabled: ttsEnabled,
      }),
    }).catch(() => {});
  }, [voiceConfig, ttsEnabled]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        setNovaState("idle");
        hideHud();
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  const speakReply = useCallback(
    async (text: string) => {
      if (!ttsEnabled || !text) return;
      try {
        if (audioRef.current) {
          audioRef.current.pause();
          audioRef.current = null;
        }
        setNovaState("speaking");
        const res = await fetch(`${API_BASE}/api/voice/speak`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            text,
            voice: voiceConfig.voice,
            rate_percent: voiceConfig.ratePercent,
            pitch_hz: voiceConfig.pitchHz,
          }),
        });
        if (!res.ok) {
          setNovaState("idle");
          return;
        }
        const blob = await res.blob();
        const url = URL.createObjectURL(blob);
        const audio = new Audio(url);
        audioRef.current = audio;
        audio.onended = () => {
          URL.revokeObjectURL(url);
          setNovaState("idle");
        };
        await audio.play();
      } catch {
        setNovaState("idle");
      }
    },
    [ttsEnabled, voiceConfig]
  );

  const sendMessage = useCallback(
    async (text: string) => {
      const trimmed = text.trim();
      if (!trimmed) return;

      setMessages((prev) => [
        ...prev.slice(-24),
        { id: crypto.randomUUID(), role: "user", content: trimmed },
      ]);
      setInput("");

      if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
        wsRef.current.send(JSON.stringify({ message: trimmed, session_id: "desktop" }));
        return;
      }

      setNovaState("thinking");
      try {
        const res = await fetch(`${API_BASE}/api/chat`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ message: trimmed, session_id: "desktop" }),
        });
        const data = await res.json();
        const reply = data.reply ?? "No response.";
        setMessages((prev) => [
          ...prev.slice(-24),
          {
            id: crypto.randomUUID(),
            role: "assistant",
            content: reply,
            tools: data.tool_events,
          },
        ]);
        if (data.pending_confirmation) {
          setPending(data.pending_confirmation);
        }
        speakReply(reply);
      } catch {
        setMessages((prev) => [
          ...prev.slice(-24),
          {
            id: crypto.randomUUID(),
            role: "assistant",
            content: "Nova backend offline on 127.0.0.1:8765.",
          },
        ]);
      } finally {
        setNovaState("idle");
      }
    },
    [speakReply]
  );

  useEffect(() => {
    let active = true;

    const pollStats = async () => {
      if (document.hidden) return;
      try {
        const res = await fetch(`${API_BASE}/api/system/stats`);
        if (res.ok && active) {
          setStats(await res.json());
          setConnected(true);
        }
      } catch {
        if (active) setConnected(false);
      }
    };

    pollStats();
    const timer = setInterval(pollStats, 15000);

    fetch(`${API_BASE}/api/voice/voices`)
      .then((r) => (r.ok ? r.json() : []))
      .then((list) => active && Array.isArray(list) && setVoices(list))
      .catch(() => {});

    fetch(`${API_BASE}/api/voice/status`)
      .then((r) => (r.ok ? r.json() : null))
      .then((st) => active && st?.last_pitch_hz && setDetectedPitchHz(st.last_pitch_hz))
      .catch(() => {});

    fetch(`${API_BASE}/api/pairing/qr`)
      .then((r) => (r.ok ? r.json() : null))
      .then((p) => active && p?.pairing_uri && setPairingUri(p.pairing_uri))
      .catch(() => {});

    let reconnectTimer: ReturnType<typeof setTimeout> | null = null;

    const connectWs = () => {
      if (!active) return;
      const ws = new WebSocket(WS_URL);
      wsRef.current = ws;
      ws.onopen = () => active && setConnected(true);
      ws.onclose = () => {
        if (!active) return;
        setConnected(false);
        reconnectTimer = setTimeout(connectWs, 3000);
      };
      ws.onmessage = (event) => {
        const data = JSON.parse(event.data);
        if (data.type === "wake") {
          showHud();
          setNovaState("listening");
        } else if (data.type === "sleep") {
          setNovaState("idle");
          hideHud();
        } else if (data.type === "user_message") {
          setMessages((prev) => [
            ...prev.slice(-24),
            { id: crypto.randomUUID(), role: "user", content: data.content },
          ]);
        } else if (data.type === "state") {
          setNovaState(data.state);
        } else if (data.type === "response") {
          setMessages((prev) => [
            ...prev.slice(-24),
            {
              id: crypto.randomUUID(),
              role: "assistant",
              content: data.reply,
              tools: data.tool_events,
            },
          ]);
          if (data.pending_confirmation) {
            setPending(data.pending_confirmation);
          }
          if (data.source !== "voice") {
            speakReply(data.reply);
          }
        }
      };
    };

    connectWs();

    return () => {
      active = false;
      clearInterval(timer);
      if (reconnectTimer) clearTimeout(reconnectTimer);
      wsRef.current?.close();
    };
  }, [speakReply]);

  useEffect(() => {
    fetch(`${API_BASE}/api/voice/toggle?enabled=${micActive}`, { method: "POST" }).catch(() => {});
  }, [micActive]);

  const handleConfirm = async (actionId: string, approved: boolean) => {
    try {
      const res = await fetch(`${API_BASE}/api/confirm/${actionId}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ approved }),
      });
      const data = await res.json();
      setMessages((prev) => [
        ...prev.slice(-24),
        { id: crypto.randomUUID(), role: "assistant", content: data.message ?? "Done." },
      ]);
    } finally {
      setPending(null);
    }
  };

  const setMode = (mode: "spotlight" | "dashboard") => {
    setViewMode(mode);
    switchTauriMode(mode);
  };

  const lastAssistantMsg = [...messages].reverse().find((m) => m.role === "assistant")?.content ?? "";

  if (viewMode === "dashboard") {
    return (
      <DashboardView
        novaState={novaState}
        connected={connected}
        stats={stats}
        messages={messages}
        pending={pending}
        input={input}
        micActive={micActive}
        ttsEnabled={ttsEnabled}
        persona={persona}
        voices={voices}
        voiceConfig={voiceConfig}
        detectedPitchHz={detectedPitchHz}
        pairingUri={pairingUri}
        onPersonaChange={setPersona}
        onVoiceChange={setVoiceConfig}
        onPreviewVoice={() => speakReply("Hello Aneeq, I am Nova. My voice and persona are ready.")}
        onInputChange={setInput}
        onSend={sendMessage}
        onToggleMic={() => setMicActive((v) => !v)}
        onToggleTts={() => setTtsEnabled((v) => !v)}
        onSwitchToSpotlight={() => setMode("spotlight")}
        onHide={() => hideHud()}
        onConfirm={handleConfirm}
      />
    );
  }

  return (
    <SpotlightHud
      novaState={novaState}
      micActive={micActive}
      input={input}
      lastReply={lastAssistantMsg}
      pending={pending}
      onInputChange={setInput}
      onSend={sendMessage}
      onToggleMic={() => setMicActive((v) => !v)}
      onOpenDashboard={() => setMode("dashboard")}
      onHide={() => hideHud()}
      onConfirm={handleConfirm}
    />
  );
}

export default App;
