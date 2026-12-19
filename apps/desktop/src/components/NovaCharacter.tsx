import React, { useState } from "react";
import { NovaState } from "./NovaOrb";

export type PersonaType = "male" | "female" | "bot";

interface NovaCharacterProps {
  persona: PersonaType;
  state: NovaState;
  size?: "sm" | "lg";
}

const AVATAR_SRC: Record<PersonaType, string> = {
  male: "/avatars/nova_male.png",
  female: "/avatars/nova_female.png",
  bot: "/avatars/nova_bot.png",
};

const STATE_RING: Record<NovaState, string> = {
  idle: "rgba(34, 211, 238, 0.25)",
  listening: "rgba(52, 211, 153, 0.45)",
  thinking: "rgba(167, 139, 250, 0.45)",
  speaking: "rgba(56, 189, 248, 0.55)",
};

export const NovaCharacter: React.FC<NovaCharacterProps> = ({
  persona,
  state,
  size = "lg",
}) => {
  const [tilt, setTilt] = useState({ x: 0, y: 0 });
  const ring = STATE_RING[state];
  const isSpeaking = state === "speaking";
  const isListening = state === "listening";

  if (size === "sm") {
    return (
      <div className="relative w-12 h-12 rounded-full overflow-hidden border border-cyan-400/40 shrink-0">
        <img
          src={AVATAR_SRC[persona]}
          alt={`Nova ${persona}`}
          className="w-full h-full object-cover object-top"
          draggable={false}
        />
      </div>
    );
  }

  return (
    <div
      onMouseMove={(e) => {
        const rect = e.currentTarget.getBoundingClientRect();
        const x = ((e.clientX - rect.left) / rect.width - 0.5) * 8;
        const y = ((e.clientY - rect.top) / rect.height - 0.5) * -8;
        setTilt({ x, y });
      }}
      onMouseLeave={() => setTilt({ x: 0, y: 0 })}
      className="relative flex items-end justify-center w-44 h-40 shrink-0 select-none"
    >
      {/* Subtle bottom/back rim glow (never tints the face) */}
      <div
        className="absolute bottom-2 w-32 h-16 rounded-full blur-2xl opacity-50 pointer-events-none transition-colors duration-500"
        style={{ background: ring }}
      />

      {isListening && (
        <div className="absolute inset-4 rounded-full border border-emerald-400/40 animate-ping pointer-events-none" />
      )}

      <div
        className="relative z-10 transition-transform duration-200 ease-out"
        style={{
          transform: `perspective(600px) rotateY(${tilt.x}deg) rotateX(${tilt.y}deg)`,
        }}
      >
        <img
          src={AVATAR_SRC[persona]}
          alt={`Nova ${persona} persona`}
          className={`w-40 h-40 object-contain object-bottom drop-shadow-[0_8px_18px_rgba(0,0,0,0.7)] ${
            isSpeaking ? "char-speak-pulse" : "char-alive"
          }`}
          draggable={false}
        />
      </div>

      {isSpeaking && (
        <div className="absolute bottom-1.5 left-1/2 -translate-x-1/2 z-20 flex items-end gap-1 h-4 px-2.5 py-1 rounded-full bg-black/70 border border-cyan-400/40">
          {[0, 0.12, 0.24, 0.1, 0.2].map((delay, idx) => (
            <span
              key={idx}
              className="w-1 h-full rounded-full bg-cyan-400 eq-bar"
              style={{ animationDelay: `${delay}s` }}
            />
          ))}
        </div>
      )}
    </div>
  );
};
