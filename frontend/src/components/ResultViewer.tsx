"use client";

import ReactMarkdown from "react-markdown";

interface ResultViewerProps {
  article: string | null;
  status: "idle" | "generating" | "complete" | "error";
}

export default function ResultViewer({ article, status }: ResultViewerProps) {
  if (status === "idle") {
    return (
      <div className="flex items-center justify-center h-64">
        <p className="text-sm italic text-on-surface-dim text-center max-w-[30ch] leading-relaxed">
          Your article will appear here once the agents finish.
        </p>
      </div>
    );
  }

  if (status === "generating") {
    return (
      <div className="flex flex-col items-center justify-center h-64 gap-5">
        <div className="h-7 w-7 rounded-full border-2 border-surface-highest border-t-primary animate-spin" />
        <p className="text-xs italic text-on-surface-dim text-center max-w-[36ch] leading-relaxed">
          Agents are crafting your article — this may take a few minutes on CPU.
        </p>
      </div>
    );
  }

  if (status === "error") {
    return (
      <div className="flex items-center justify-center h-64">
        <p className="text-sm text-status-error text-center max-w-[36ch] leading-relaxed">
          An error occurred. Check the agent logs for details.
        </p>
      </div>
    );
  }

  if (!article) return null;

  function handleDownload() {
    if (!article) return;
    const blob = new Blob([article], { type: "text/markdown" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "article.md";
    a.click();
    URL.revokeObjectURL(url);
  }

  return (
    <div className="space-y-5">
      <div className="flex justify-end">
        <button
          onClick={handleDownload}
          className="flex items-center gap-1.5 px-3.5 py-1.5 rounded-[6px] bg-surface-high border border-[rgba(65,71,84,0.2)] text-[0.6rem] font-sans font-semibold tracking-[0.12em] uppercase text-on-surface-variant hover:text-primary hover:bg-surface-highest transition-all duration-150"
        >
          <svg
            width="10"
            height="10"
            viewBox="0 0 12 12"
            fill="none"
            aria-hidden="true"
          >
            <path
              d="M6 1v7M3 5.5l3 3 3-3M2 11h8"
              stroke="currentColor"
              strokeWidth="1.6"
              strokeLinecap="round"
              strokeLinejoin="round"
            />
          </svg>
          Download .md
        </button>
      </div>
      <div className="bg-surface-lowest rounded-lg p-6 border border-[rgba(65,71,84,0.12)]">
        <article className="prose prose-invert max-w-none text-[0.875rem] leading-[1.7]">
          <ReactMarkdown>{article}</ReactMarkdown>
        </article>
      </div>
    </div>
  );
}
