import React from "react";
import { Cpu, HardDrive, Battery } from "lucide-react";

export interface SystemStats {
  os_name: string;
  cpu_percent: number;
  memory_percent: number;
  memory_used_gb: number;
  memory_total_gb: number;
  disk_percent: number;
  battery_percent: number | null;
  power_plugged: boolean | null;
}

interface SystemTelemetryProps {
  stats: SystemStats | null;
  connected: boolean;
}

export const SystemTelemetry: React.FC<SystemTelemetryProps> = ({ stats, connected }) => {
  return (
    <div className="flex items-center gap-2 text-[11px] font-mono text-slate-300">
      <span
        className={`inline-flex items-center gap-1.5 rounded-full px-2 py-0.5 border ${
          connected
            ? "border-emerald-500/30 bg-emerald-500/10 text-emerald-300"
            : "border-rose-500/30 bg-rose-500/10 text-rose-300"
        }`}
      >
        <span
          className={`h-1.5 w-1.5 rounded-full ${
            connected ? "bg-emerald-400" : "bg-rose-400"
          }`}
        />
        {connected ? stats?.os_name ?? "Online" : "Offline"}
      </span>

      {stats && (
        <>
          <span className="inline-flex items-center gap-1 rounded-full bg-white/5 border border-white/10 px-2 py-0.5">
            <Cpu className="h-3 w-3 text-cyan-400" />
            {stats.cpu_percent.toFixed(0)}%
          </span>
          <span className="inline-flex items-center gap-1 rounded-full bg-white/5 border border-white/10 px-2 py-0.5">
            <HardDrive className="h-3 w-3 text-violet-400" />
            {stats.memory_percent.toFixed(0)}%
          </span>
          {stats.battery_percent !== null && (
            <span className="inline-flex items-center gap-1 rounded-full bg-white/5 border border-white/10 px-2 py-0.5">
              <Battery className="h-3 w-3 text-emerald-400" />
              {stats.battery_percent.toFixed(0)}%
            </span>
          )}
        </>
      )}
    </div>
  );
};
