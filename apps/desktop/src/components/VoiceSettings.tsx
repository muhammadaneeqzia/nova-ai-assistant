import React from "react";
import { Play, X } from "lucide-react";

export interface VoicePreset {
  id: string;
  label: string;
  gender: "Male" | "Female";
  accent: string;
  style: string;
}

export interface VoiceConfig {
  voice: string;
  pitchHz: number;
  ratePercent: number;
}

interface VoiceSettingsProps {
  voices: VoicePreset[];
  config: VoiceConfig;
  detectedPitchHz: number | null;
  onChange: (next: VoiceConfig) => void;
  onPreview: () => void;
  onClose: () => void;
}

export const VoiceSettings: React.FC<VoiceSettingsProps> = ({
  voices,
  config,
  detectedPitchHz,
  onChange,
  onPreview,
  onClose,
}) => {
  const applyMatchedPitch = () => {
    if (!detectedPitchHz) return;
    const isFemaleVoice = detectedPitchHz >= 165;
    const offset = Math.max(-20, Math.min(20, Math.round((detectedPitchHz - (isFemaleVoice ? 200 : 120)) / 4)));
    onChange({
      ...config,
      voice: isFemaleVoice ? "en-US-AvaNeural" : "en-US-AndrewNeural",
      pitchHz: offset,
    });
  };

  return (
    <div className="rounded-xl border border-cyan-400/25 bg-slate-950/90 p-3 space-y-3 text-xs">
      <div className="flex items-center justify-between">
        <span className="font-semibold text-white">Nova Neural Voice Settings</span>
        <button
          type="button"
          onClick={onClose}
          className="p-1 rounded-md text-slate-400 hover:text-white hover:bg-white/10 transition"
          title="Close"
        >
          <X className="h-3.5 w-3.5" />
        </button>
      </div>

      <div className="grid grid-cols-2 gap-1.5 max-h-36 overflow-y-auto pr-1">
        {voices.map((v) => {
          const selected = v.id === config.voice;
          return (
            <button
              key={v.id}
              type="button"
              onClick={() => onChange({ ...config, voice: v.id })}
              className={`text-left rounded-lg px-2.5 py-1.5 border transition ${
                selected
                  ? "bg-cyan-500/20 border-cyan-400/50 text-white"
                  : "bg-white/5 border-white/10 text-slate-300 hover:bg-white/10"
              }`}
            >
              <div className="flex items-center justify-between">
                <span className="font-medium">{v.label}</span>
                <span className="text-[10px] text-cyan-300">
                  {v.gender} · {v.accent}
                </span>
              </div>
              <div className="text-[10px] text-slate-400 truncate">{v.style}</div>
            </button>
          );
        })}
      </div>

      <div className="grid grid-cols-2 gap-3">
        <label className="space-y-1">
          <div className="flex justify-between text-[11px] text-slate-300">
            <span>Pitch</span>
            <span className="font-mono text-cyan-300">
              {config.pitchHz >= 0 ? `+${config.pitchHz}` : config.pitchHz}Hz
            </span>
          </div>
          <input
            type="range"
            min={-25}
            max={25}
            step={1}
            value={config.pitchHz}
            onChange={(e) => onChange({ ...config, pitchHz: Number(e.target.value) })}
            className="w-full accent-cyan-400"
          />
        </label>

        <label className="space-y-1">
          <div className="flex justify-between text-[11px] text-slate-300">
            <span>Speed</span>
            <span className="font-mono text-cyan-300">
              {config.ratePercent >= 0 ? `+${config.ratePercent}` : config.ratePercent}%
            </span>
          </div>
          <input
            type="range"
            min={-35}
            max={35}
            step={5}
            value={config.ratePercent}
            onChange={(e) => onChange({ ...config, ratePercent: Number(e.target.value) })}
            className="w-full accent-cyan-400"
          />
        </label>
      </div>

      <div className="flex items-center justify-between gap-2">
        <div className="text-[10px] text-slate-400">
          {detectedPitchHz ? (
            <button
              type="button"
              onClick={applyMatchedPitch}
              className="text-cyan-300 hover:underline"
            >
              Detected mic pitch: {detectedPitchHz} Hz (Click to match)
            </button>
          ) : (
            <span>Speak to detect your mic pitch</span>
          )}
        </div>
        <button
          type="button"
          onClick={onPreview}
          className="inline-flex items-center gap-1.5 rounded-lg bg-cyan-500 hover:bg-cyan-400 text-slate-950 font-medium px-3 py-1.5 transition"
        >
          <Play className="h-3 w-3" />
          Preview Voice
        </button>
      </div>
    </div>
  );
};
