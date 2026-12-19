# Nova Low-Resource Performance Architecture (Core i3 1st-Gen Target)

Nova is engineered to run smoothly on legacy hardware (**Intel Core i3 1st-Gen / 4GB RAM**) on both macOS and Windows.

## 1. Resource Budget Targets
- **Idle / Sleep Mode:** `< 1% CPU`, `< 80 MB RAM` total (Desktop HUD + Python backend).
- **Active Command / Voice:** `< 10% CPU` (AI reasoning, STT, and TTS are offloaded to cloud APIs; no local PyTorch/LLM/Whisper weights loaded into RAM).

## 2. Architectural Rules
1. **No Heavy Local ML Models by Default:**
   - Never load `faster-whisper`, `torch`, or local LLMs into memory unless the user explicitly opts in.
   - Use **Cloud STT** (OpenAI Whisper API / Gemini) or **Web Speech API** + **Cloud/Edge TTS** (`edge-tts` / native `afplay` / Windows `MediaPlayer`).
2. **Sleep-First HUD:**
   - When Nova is in `sleep` mode, animations pause, telemetry polling suspends, and the window stays hidden/minimized until `"Hey Nova"` or `Alt+Space` wakes it.
3. **Zero Background File Watchers in Normal Mode:**
   - `uvicorn` runs without `--reload` unless `NOVA_RELOAD=true` is explicitly set.
4. **Release Binaries Over Dev Servers:**
   - End-users run the compiled Tauri binary + Python backend without Vite/Cargo watchers.
