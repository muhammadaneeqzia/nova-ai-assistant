# Nova UI Design Specification

## 1. Visual Identity & Aesthetic
- **Theme:** Deep obsidian glassmorphism (`rgba(10, 12, 18, 0.82)` with `backdrop-filter: blur(24px)`), crisp hairline borders (`rgba(255, 255, 255, 0.08)`), and a dynamic **Nova Core Orb** with state-driven glow:
  - `idle`: Calm cyan-indigo pulse
  - `listening`: Responsive teal-emerald audio ring
  - `thinking`: Rotating violet-cyan energy aura
  - `speaking`: Warm-cyan harmonic pulse
- **Typography:** Clean geometric sans (`Inter` / system SF Pro / Segoe UI) with `JetBrains Mono` for command/tool telemetry.

## 2. Desktop Modes (Tauri v2)
1. **Floating Spotlight HUD (Default Pop-up):** Frameless, transparent, always-on-top window toggled via `Cmd+Shift+Space` / `Alt+Space` or `"Hey Nova"`.
   - Top bar: Nova Orb + State badge + System Health pills (CPU / RAM / Battery) + Voice/Expand controls.
   - Command Input: Instant focus input with microphone trigger.
   - Live Stream: Compact response cards, tool execution pills, and inline Approve/Cancel confirmation cards.
2. **System Tray:** Always-resident menu bar / tray icon with Quick Toggle, Mute Wake Word, Open Dashboard, and Quit.
