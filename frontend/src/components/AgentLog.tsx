"use client";

import type { AgentEvent } from "@/lib/sse";

const AGENT_CHIP: Record<string, string> = {
  researcher: "bg-[#1a2e1a] text-[#7dd6a0]",
  writer: "bg-[#192334] text-[#93c5fd]",
  editor: "bg-[#2e2518] text-[#fbbf24]",
  orchestrator: "bg-secondary-container text-on-secondary-container",
};

const STATUS_COLOR: Record<string, string> = {
  error: "text-status-error",
  done: "text-status-success",
  complete: "text-status-success",
  revision: "text-status-warn",
  working: "text-on-surface-dim",
};

interface AgentLogProps {
  events: AgentEvent[];
}

export default function AgentLog({ events }: AgentLogProps) {
  if (events.length === 0) {
    return (
      <div className="flex items-center justify-center h-44">
        <p className="text-xs italic text-on-surface-dim text-center leading-relaxed max-w-[22ch]">
          Agent logs will appear here once generation starts.
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-1.5 max-h-[400px] overflow-y-auto scrollbar-curator pr-1">
      {events.map((evt, i) => {
        const chipClass =
          AGENT_CHIP[evt.agent] ?? "bg-surface-high text-on-surface-variant";
        const msgClass = STATUS_COLOR[evt.status] ?? "text-on-surface-variant";
        const time = new Date(evt.timestamp).toLocaleTimeString([], {
          hour: "2-digit",
          minute: "2-digit",
          second: "2-digit",
        });

        return (
          <div
            key={i}
            className="flex items-start gap-1.5 text-[0.68rem] leading-5 font-mono"
          >
            <span className="text-on-surface-dim shrink-0 mt-0.5 tabular-nums">
              {time}
            </span>
            <span
              className={`shrink-0 px-1.5 py-0.5 rounded-full font-sans font-semibold text-[0.58rem] tracking-wider uppercase ${chipClass}`}
            >
              {evt.agent}
            </span>
            <span className={`shrink-0 ${msgClass}`}>[{evt.status}]</span>
            <span className="text-on-surface break-words min-w-0">
              {evt.message}
            </span>
          </div>
        );
      })}
    </div>
  );
}
