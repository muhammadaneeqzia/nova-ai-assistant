# Nova — Cross-Platform AI Desktop Assistant

[![CI](https://img.shields.io/badge/CI-pytest%20%2B%20vite%20%2B%20tauri-0ea5e9)](#)
[![Platforms](https://img.shields.io/badge/Platforms-macOS%20%7C%20Windows-22d3ee)](#)
[![License: MIT](https://img.shields.io/badge/License-MIT-emerald.svg)](./LICENSE)

**Nova** is a lightweight, Jarvis-style cross-platform AI desktop assistant for **macOS** and **Windows**—built with **Tauri v2 + React + TypeScript + Tailwind CSS** and a **Python FastAPI + WebSocket** backend.

![Nova Banner](./docs/assets/social-preview.png)

It combines an always-ready **Floating Spotlight HUD**, a **Full System Dashboard** with animated 3D personas, **offline desktop automation** (runs without any API key), **bilingual English/Urdu voice control** (`"Hey Nova"`), and a **Mobile Remote PWA**.

### Desktop Dashboard Preview
![Nova Desktop Dashboard](./docs/assets/nova-dashboard.jpg)

---

## Key Features

- **Dual Desktop UI Modes (Tauri v2 + React)**
  - **Full Dashboard:** Left navigation sidebar, animated 3D Male/Female/Bot personas, live `OS / CPU / RAM / Disk / Battery / Network` telemetry, tool-execution cards, Quick Tools, and Skills & Plugins toggles.
  - **Floating Spotlight HUD (`Cmd+Shift+Space` on macOS / `Ctrl+Shift+Space` on Windows):** Compact translucent overlay with glowing Nova Core Orb and live audio waveform.
- **Offline-First Desktop Control (Zero API Key Required)**
  - Open/quit apps, check system health, inspect top RAM/CPU processes, play YouTube videos directly (`play_youtube`), move Desktop screenshots to Trash, capture screenshots, adjust volume, and search files locally.
- **Voice Pipeline (`"Hey Nova"`)**
  - Energy-gated background mic listener (`<1% CPU` in standby) with automatic self-echo muting during TTS playback.
  - **12 Natural Neural Voices** (Male & Female, English + Urdu `ur-PK-AsadNeural` / `ur-PK-UzmaNeural`) with pitch & speed controls.
- **Multi-LLM Support**
  - Works with **Google Gemini** (`gemini-3.5-flash-lite`), **OpenAI**, or local **Ollama** for open-ended reasoning and tool calling.
- **Mobile Remote PWA (`apps/mobile-pwa/`)**
  - Control your PC remotely over Tailscale / Cloudflare Tunnel with QR pairing (`/api/pairing/qr`).

---

## Project Structure

```text
nova/
├── .github/workflows/ci.yml   # Automated backend & frontend CI checks
├── apps/
│   ├── desktop/               # Tauri v2 + React + Tailwind Desktop HUD & Dashboard
│   └── mobile-pwa/            # Mobile-first Remote Control PWA
├── backend/
│   ├── main.py                # FastAPI + WebSocket server entrypoint
│   ├── nova_core/
│   │   ├── os_bridge/         # Cross-platform macOS (Darwin) & Windows drivers
│   │   ├── tools/             # @registry.register tool system & OS actions
│   │   ├── llm/               # Offline intent router + Gemini/OpenAI/Ollama providers
│   │   ├── voice/             # Background wake listener, STT, & 12-voice neural TTS
│   │   ├── memory/            # SQLite conversation history & audit logs
│   │   └── server/            # REST & WebSocket API with Bearer token auth
│   └── tests/                 # Pytest suite
├── docs/                      # Architecture, UI, and Core i3 performance specs
├── LICENSE
├── SECURITY.md
└── CONTRIBUTING.md
```

---

## Quick Start

### 1. Backend Setup (macOS & Windows)
```bash
cd nova/backend
python3 -m venv .venv
source .venv/bin/activate        # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # Optional: add GEMINI_API_KEY or OPENAI_API_KEY
python main.py
```

### 2. Desktop App (Tauri + React)
```bash
cd nova/apps/desktop
npm install
npm run tauri dev
```

### 3. Mobile Remote PWA (Optional)
```bash
cd nova/apps/mobile-pwa
npm install
npm run dev
```

---

## Security & Privacy
- API keys live strictly in `backend/.env` (gitignored—never committed).
- Remote endpoints are protected by Bearer token auth (`NOVA_REMOTE_TOKEN`).
- File deletions move items to the OS **Trash / Recycle Bin** rather than permanent deletion.
- See [SECURITY.md](./SECURITY.md) for details and vulnerability reporting.

## Contributing
Contributions are welcome! Please read [CONTRIBUTING.md](./CONTRIBUTING.md) before opening a pull request.

## License
Released under the [MIT License](./LICENSE).
