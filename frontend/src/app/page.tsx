"use client";

import { useState, useRef, useCallback } from "react";
import TopicForm from "@/components/TopicForm";
import AgentLog from "@/components/AgentLog";
import ResultViewer from "@/components/ResultViewer";
import { createSSEConnection, type AgentEvent } from "@/lib/sse";

type AppStatus = "idle" | "generating" | "complete" | "error";

export default function Home() {
  const [status, setStatus] = useState<AppStatus>("idle");
  const [events, setEvents] = useState<AgentEvent[]>([]);
  const [article, setArticle] = useState<string | null>(null);
  const cleanupRef = useRef<(() => void) | null>(null);

  const handleSubmit = useCallback(
    async (topic: string, keywords: string[]) => {
      setEvents([]);
      setArticle(null);
      setStatus("generating");

      try {
        const res = await fetch("/api/generate", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ topic, keywords }),
        });

        if (!res.ok) {
          setStatus("error");
          return;
        }

        const { task_id } = await res.json();

        cleanupRef.current = createSSEConnection(
          `/api/stream/${task_id}`,
          (event) => setEvents((prev) => [...prev, event]),
          async () => {
            const resultRes = await fetch(`/api/result/${task_id}`);
            if (resultRes.ok) {
              const data = await resultRes.json();
              if (data.status === "complete" && data.article) {
                setArticle(data.article);
                setStatus("complete");
              } else {
                setStatus("error");
              }
            } else {
              setStatus("error");
            }
          },
          () => setStatus("error"),
        );
      } catch {
        setStatus("error");
      }
    },
    [],
  );

  const isActive = status === "generating";

  return (
    <div className="min-h-screen bg-surface text-on-surface">
      {/* ── Header ─────────────────────────────────────────────── */}
      <header className="bg-surface-lowest">
        <div className="max-w-7xl mx-auto px-10 py-6 flex items-end justify-between">
          {/* Brand lockup */}
          <div>
            <p className="font-heading text-[0.6rem] font-semibold tracking-[0.3em] uppercase text-on-surface-dim mb-1.5">
              Multi-Agent Content Agency
            </p>
            <h1 className="font-heading font-extrabold text-[2.75rem] leading-none tracking-[-0.035em] text-on-surface">
              BLOGGER
            </h1>
          </div>

          {/* System status */}
          <div className="flex items-center gap-2.5 pb-1">
            <span
              className={[
                "inline-block h-2.5 w-2.5 rounded-full shrink-0 transition-colors duration-300",
                isActive ? "bg-primary agent-pulse" : "",
                status === "complete" ? "bg-status-success" : "",
                status === "error" ? "bg-status-error" : "",
                status === "idle" ? "bg-surface-highest" : "",
              ].join(" ")}
            />
            <span className="text-[0.7rem] font-sans tracking-wide text-on-surface-variant">
              {status === "idle" && "Ready"}
              {status === "generating" && "Agents working…"}
              {status === "complete" && "Complete"}
              {status === "error" && "Error"}
            </span>
          </div>
        </div>
      </header>

      {/* ── Main layout ────────────────────────────────────────── */}
      <div className="max-w-7xl mx-auto px-10 py-10 grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* ── Left column ──────────────────────────────────────── */}
        <aside className="lg:col-span-1 flex flex-col gap-8">
          {/* New Article panel */}
          <div className="bg-surface-low rounded-lg ghost-border overflow-hidden">
            <div className="bg-surface-high px-5 py-3">
              <h2 className="font-heading font-semibold text-[0.6rem] tracking-[0.25em] uppercase text-on-surface-variant">
                New Article
              </h2>
            </div>
            <div className="px-5 py-5">
              <TopicForm onSubmit={handleSubmit} disabled={isActive} />
            </div>
          </div>

          {/* Agent Activity panel */}
          <div className="bg-surface-low rounded-lg ghost-border overflow-hidden">
            <div className="bg-surface-high px-5 py-3 flex items-center gap-2.5">
              {isActive && (
                <span className="inline-block h-2 w-2 rounded-full bg-primary agent-pulse shrink-0" />
              )}
              <h2 className="font-heading font-semibold text-[0.6rem] tracking-[0.25em] uppercase text-on-surface-variant">
                Agent Activity
              </h2>
            </div>
            <div className="px-4 py-4">
              <AgentLog events={events} />
            </div>
          </div>
        </aside>

        {/* ── Right column ─────────────────────────────────────── */}
        <main className="lg:col-span-2">
          <div className="bg-surface-low rounded-lg ghost-border overflow-hidden h-full">
            <div className="bg-surface-high px-5 py-3">
              <h2 className="font-heading font-semibold text-[0.6rem] tracking-[0.25em] uppercase text-on-surface-variant">
                Generated Article
              </h2>
            </div>
            <div className="px-6 py-6">
              <ResultViewer article={article} status={status} />
            </div>
          </div>
        </main>
      </div>
    </div>
  );
}
