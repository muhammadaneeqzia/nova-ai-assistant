import React from "react";
import { ShieldAlert, Check, X } from "lucide-react";

export interface PendingConfirmation {
  action_id: string;
  tool_name: string;
  arguments: Record<string, unknown>;
}

interface ConfirmationCardProps {
  pending: PendingConfirmation;
  onDecision: (actionId: string, approved: boolean) => void;
}

export const ConfirmationCard: React.FC<ConfirmationCardProps> = ({
  pending,
  onDecision,
}) => {
  return (
    <div className="rounded-xl border border-amber-400/30 bg-amber-500/10 p-3 text-xs">
      <div className="flex items-center gap-2 text-amber-300 font-medium mb-1.5">
        <ShieldAlert className="h-4 w-4 shrink-0" />
        <span>Action Approval Required: {pending.tool_name}</span>
      </div>
      <pre className="rounded-lg bg-black/40 p-2 font-mono text-[11px] text-slate-300 overflow-x-auto mb-2.5">
        {JSON.stringify(pending.arguments, null, 2)}
      </pre>
      <div className="flex items-center gap-2 justify-end">
        <button
          type="button"
          onClick={() => onDecision(pending.action_id, false)}
          className="inline-flex items-center gap-1 rounded-lg border border-white/10 bg-white/5 px-3 py-1.5 text-slate-200 hover:bg-white/10 transition"
        >
          <X className="h-3.5 w-3.5" />
          Cancel
        </button>
        <button
          type="button"
          onClick={() => onDecision(pending.action_id, true)}
          className="inline-flex items-center gap-1 rounded-lg bg-cyan-500 px-3 py-1.5 font-medium text-slate-950 hover:bg-cyan-400 transition"
        >
          <Check className="h-3.5 w-3.5" />
          Approve
        </button>
      </div>
    </div>
  );
};
