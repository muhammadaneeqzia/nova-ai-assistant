import React from "react";

export type NovaState = "idle" | "listening" | "thinking" | "speaking";

interface NovaOrbProps {
  state: NovaState;
  size?: "sm" | "md";
}

const STATE_STYLES: Record<NovaState, { ring: string; core: string; glow: string }> = {
  idle: {
    ring: "from-cyan-400 via-sky-500 to-indigo-500",
    core: "from-cyan-300/80 to-indigo-600/80",
    glow: "shadow-[0_0_22px_rgba(34,211,238,0.45)]",
  },
  listening: {
    ring: "from-emerald-400 via-teal-400 to-cyan-500",
    core: "from-emerald-300/90 to-cyan-600/90",
    glow: "shadow-[0_0_28px_rgba(52,211,153,0.65)]",
  },
  thinking: {
    ring: "from-violet-400 via-fuchsia-500 to-cyan-400",
    core: "from-violet-300/90 to-fuchsia-600/90",
    glow: "shadow-[0_0_30px_rgba(167,139,250,0.7)]",
  },
  speaking: {
    ring: "from-sky-300 via-cyan-400 to-blue-500",
    core: "from-sky-200/90 to-blue-600/90",
    glow: "shadow-[0_0_26px_rgba(56,189,248,0.6)]",
  },
};

export const NovaOrb: React.FC<NovaOrbProps> = ({ state, size = "md" }) => {
  const palette = STATE_STYLES[state];
  const dims = size === "sm" ? "h-8 w-8" : "h-10 w-10";

  return (
    <div className={`relative flex items-center justify-center ${dims} shrink-0`}>
      <div
        className={`absolute inset-0 rounded-full bg-gradient-to-tr ${palette.ring} ${palette.glow} opacity-80 ${
          state === "thinking" ? "orb-spin" : "orb-pulse"
        }`}
      />
      <div className="relative h-[78%] w-[78%] rounded-full bg-slate-950/90 flex items-center justify-center border border-white/15">
        <div
          className={`h-[62%] w-[62%] rounded-full bg-gradient-to-br ${palette.core} blur-[0.5px]`}
        />
      </div>
    </div>
  );
};
