# Nova — Cross-Platform AI Desktop Assistant (Master Plan)

**Nova** is a full-featured, Jarvis-style AI assistant built to run natively on both **macOS** and **Windows** from a single codebase, with a sleek floating HUD, `"Hey Nova"` voice activation, deep OS & app control, and **remote mobile access**.

---

## 1. High-Level Architecture

Everything lives in **one monorepo** (`nova/`). **Tauri v2** provides the lightweight desktop shell, system tray, global hotkeys, and translucent floating HUD, while a bundled **Python FastAPI sidecar** handles AI reasoning, voice processing, memory, and cross-platform OS automation.

```text
+-------------------------------------------------------------------+
|                        NOVA DESKTOP APP                           |
|  +-----------------------------+   +---------------------------+  |
|  |   Tauri v2 + React HUD      |   |   System Tray & Hotkeys   |  |
|  |  - Glowing Orb / Mini Bar   |   |  - Alt+Space / Cmd+Shift+J|  |
|  |  - Live Transcript & Cards  |   |  - Quick Settings / Mute  |  |
|  +--------------+--------------+   +-------------+-------------+  |
|                 |       WebSocket / IPC          |                |
|  +--------------v--------------------------------v-------------+  |
|  |               Python Backend Sidecar (FastAPI)              |  |
|  |  +----------------+  +---------------+  +----------------+  |  |
|  |  | Voice Pipeline |  |  LLM Brain    |  | Memory & DB    |  |  |
|  |  | - openWakeWord |  | - Tool Router |  | - SQLite       |  |  |
|  |  | - Whisper STT  |  | - Streaming   |  | - Vector Store |  |  |
|  |  | - Edge/Kokoro  |  | - Multi-Model |  | - Preferences  |  |  |
|  |  +----------------+  +-------+-------+  +----------------+  |  |
|  |                              |                              |  |
|  |  +---------------------------v---------------------------+  |  |
|  |  |          OS Abstraction Bridge (os_bridge/)           |  |  |
|  |  |   macOS Driver (Darwin)   |   Windows Driver (Win32)  |  |  |
|  |  +-------------------------------------------------------+  |  |
|  +------------------------------^------------------------------+  |
+---------------------------------|---------------------------------+
                                  | Encrypted Tunnel (Tailscale / Cloudflare)
                    +-------------+-------------+
                    |   Mobile Remote Access    |
                    | - Mobile PWA (Voice/Chat) |
                    | - Telegram / WhatsApp Bot |
                    +---------------------------+
```

---

## 2. Project Directory Structure

```text
nova/
├── PLAN.md                      # This master architecture & roadmap
├── README.md                    # Setup & developer guide
├── apps/
│   ├── desktop/                 # Tauri v2 + React + TypeScript + Tailwind
│   │   ├── src/                 # Glowing orb HUD, command bar, dashboard
│   │   └── src-tauri/           # Rust shell, tray icon, global hotkeys, sidecar config
│   └── mobile-pwa/              # Mobile-first web app for remote control
├── backend/                     # Python FastAPI + WebSocket server
│   ├── main.py                  # Server entry point (local + remote WS/REST)
│   ├── core/
│   │   ├── agent.py             # LLM orchestrator + tool calling loop
│   │   ├── providers.py         # OpenAI / Gemini / Anthropic / Ollama adapters
│   │   ├── memory.py            # SQLite history + vector memory
│   │   └── security.py          # Auth tokens, permissions, confirmation gates
│   ├── voice/
│   │   ├── wakeword.py          # "Hey Nova" detector (openWakeWord)
│   │   ├── stt.py               # Speech-to-Text (faster-whisper / cloud)
│   │   └── tts.py               # Text-to-Speech (edge-tts / Kokoro / ElevenLabs)
│   ├── os_bridge/               # Cross-platform OS control layer
│   │   ├── base.py              # Unified abstract interface
│   │   ├── macos.py             # AppleScript, open -a, mdfind, CoreAudio
│   │   ├── windows.py           # PowerShell, Win32, pycaw, Windows Search
│   │   └── common.py            # psutil, pyautogui, pynput, clipboard
│   └── plugins/                 # Modular skills (browser, files, email, calendar, etc.)
└── scripts/                     # Build & packaging scripts (.app/.dmg & .exe)
```

---

## 3. Core Capabilities & Feature Set

### A. Desktop UI & Pop-up Experience (Tauri + React)
- **Frameless Translucent HUD:** Appears centered or near the bottom edge with a glowing animated orb (idle, listening, thinking, speaking states) and collapses automatically when idle.
- **Global Hotkey + System Tray:** `Alt+Space` (Windows) / `Cmd+Shift+Space` (Mac) summons or dismisses Nova instantly from any app.
- **Full Dashboard Window:** Opened from the tray for chat history, API key management, plugin toggles, and activity logs.

### B. Voice Pipeline (`"Hey Nova"`)
- **Always-On Wake Word:** Lightweight local detection (`openWakeWord` trained/configured for `"Hey Nova"`) with push-to-talk fallback.
- **Fast STT:** `faster-whisper` locally or streaming cloud STT (OpenAI / Deepgram / Gemini) for low latency.
- **Natural TTS with Barge-In:** `edge-tts` or local `Kokoro`/`Piper` (plus ElevenLabs option). Speaking `"Nova, stop"` interrupts TTS immediately.

### C. Deep OS & App Control (`os_bridge/`)
| Capability | macOS Implementation | Windows Implementation |
| :--- | :--- | :--- |
| **Open / Focus / Quit Apps** | `open -a`, `osascript` (System Events) | `Start-Process`, `pywinauto`, Win32 API |
| **Type Text / Dictation** | `pynput` / `pbcopy` + `Cmd+V` | `pynput` / `clip` + `Ctrl+V` |
| **System Controls** | `osascript` volume/brightness, `pmset` | `pycaw` audio, WMI brightness, `rundll32` |
| **File Search** | `mdfind` (Spotlight) + Python `pathlib` | Windows Search / `fd` + Python `pathlib` |
| **Screenshots & Vision** | `screencapture` -> Multimodal LLM | `mss` / `PIL.ImageGrab` -> Multimodal LLM |
| **System Health** | `psutil` (CPU, RAM, Battery, Disk) | `psutil` (CPU, RAM, Battery, Disk) |

### D. Remote Mobile Access (Anywhere Control)
- **Encrypted Tunnel (No Port Forwarding):** Use **Tailscale** or **Cloudflare Tunnel** to securely expose Nova's FastAPI WebSocket/REST server.
- **Mobile PWA (`apps/mobile-pwa/`):** Installable on iOS/Android home screen—send text or voice commands, view live PC screenshots, and approve/deny sensitive actions.
- **Chat Bot Bridge (Optional):** Connect a private **Telegram** or **WhatsApp** bot to Nova so you can message your PC from anywhere.

### E. Security & Guardrails
- **Action Tiers:**
  - *Tier 1 (Auto-run):* Checking time/battery, searching files, opening apps, reading screen.
  - *Tier 2 (Confirm on UI/Mobile):* Sending emails/messages, deleting files, running terminal commands.
- **API Key Storage:** Stored securely in OS Keychain (`keyring` library—macOS Keychain / Windows Credential Manager), never hardcoded.
- **Remote Auth:** Device-paired JWT + PIN/biometric gate on the Mobile PWA.

---

## 4. Phased Implementation Roadmap

### Phase 1: Foundation & OS Brain (Backend Core)
- Set up Python FastAPI + WebSocket server.
- Integrate LLM provider (OpenAI / Gemini via user API key) with streaming & tool calling.
- Build `os_bridge/` (`macos.py`, `windows.py`, `common.py`) for app launching, typing text, clipboard, screenshots, and system stats.

### Phase 2: Tauri + React Floating HUD
- Initialize Tauri v2 + React + Tailwind in `apps/desktop/`.
- Build the frameless transparent orb/command bar, system tray, and global hotkey toggle.
- Bundle Python backend as a Tauri sidecar.

### Phase 3: Voice & Wake Word (`"Hey Nova"`)
- Add microphone streaming, VAD (Voice Activity Detection), `faster-whisper` STT, and `edge-tts`/`Kokoro` TTS.
- Integrate `"Hey Nova"` wake-word trigger with barge-in support.

### Phase 4: Plugins, Memory & Screen Vision
- Add SQLite conversation memory + vector recall for user preferences.
- Add screen-aware vision (capture screen -> ask Nova *"what's on my screen?"* or *"reply to this email"*).
- Add modular plugins (browser control via Playwright, file organizer, calendar/email).

### Phase 5: Remote Mobile Access & Packaging
- Build `apps/mobile-pwa/` with JWT auth and live status/screenshot feed.
- Configure Cloudflare Tunnel / Tailscale guide for anywhere access.
- Set up GitHub Actions / build scripts to produce `.dmg` (macOS) and `.exe`/`.msi` (Windows).
