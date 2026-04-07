"use client";

import { useState } from "react";

interface TopicFormProps {
  onSubmit: (topic: string, keywords: string[]) => void;
  disabled: boolean;
}

const inputClass =
  "w-full rounded-[6px] px-3.5 py-2.5 bg-surface-lowest " +
  "border border-[rgba(65,71,84,0.2)] " +
  "text-sm font-sans text-on-surface placeholder:text-on-surface-dim " +
  "outline-none transition-all duration-150 " +
  "focus:border-primary focus:ring-1 focus:ring-primary/20 " +
  "disabled:opacity-40 disabled:cursor-not-allowed";

const labelClass =
  "block font-sans text-[0.6rem] font-semibold tracking-[0.2em] uppercase text-on-surface-variant mb-2";

export default function TopicForm({ onSubmit, disabled }: TopicFormProps) {
  const [topic, setTopic] = useState("");
  const [keywords, setKeywords] = useState("");

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!topic.trim()) return;
    const kws = keywords
      .split(",")
      .map((k) => k.trim())
      .filter(Boolean);
    onSubmit(topic.trim(), kws);
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-5">
      <div>
        <label htmlFor="topic" className={labelClass}>
          Topic
        </label>
        <input
          id="topic"
          type="text"
          value={topic}
          onChange={(e) => setTopic(e.target.value)}
          placeholder="e.g. Cybersecurity Trends 2026"
          disabled={disabled}
          className={inputClass}
        />
      </div>

      <div>
        <label htmlFor="keywords" className={labelClass}>
          SEO Keywords
          <span className="ml-1.5 normal-case tracking-normal font-normal text-on-surface-dim">
            — optional, comma-separated
          </span>
        </label>
        <input
          id="keywords"
          type="text"
          value={keywords}
          onChange={(e) => setKeywords(e.target.value)}
          placeholder="e.g. zero trust, ransomware, AI"
          disabled={disabled}
          className={inputClass}
        />
      </div>

      <button
        type="submit"
        disabled={disabled || !topic.trim()}
        className="w-full mt-1 rounded-[6px] px-4 py-2.5 btn-gradient text-[0.65rem] font-heading font-bold tracking-[0.1em] uppercase text-[#001834] transition-transform duration-150 hover:scale-[1.01] active:scale-[0.99] disabled:opacity-40 disabled:cursor-not-allowed focus:outline-none focus:ring-2 focus:ring-primary/30"
      >
        {disabled ? "Generating…" : "Generate Article"}
      </button>
    </form>
  );
}
