"""Orchestrator — runs the 3-agent pipeline with optional feedback loop."""

from __future__ import annotations

import asyncio
import logging
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path

from app.agents.base import AgentEvent
from app.agents.researcher import ResearcherAgent
from app.agents.writer import WriterAgent
from app.agents.editor import EditorAgent
from app.config import settings

logger = logging.getLogger(__name__)


class ContentPipeline:
    """Coordinates Researcher → Writer → Editor with feedback loop."""

    def __init__(self, task_id: str, queue: asyncio.Queue) -> None:
        self.task_id = task_id
        self.queue = queue
        self.researcher = ResearcherAgent(queue)
        self.writer = WriterAgent(queue)
        self.editor = EditorAgent(queue)

    async def run(self, topic: str, keywords: list[str] | None = None) -> str:
        """Execute the full pipeline. Returns the final article text."""
        keywords = keywords or []
        pipeline_start = time.time()
        logger.info("[Orchestrator] Pipeline START — topic: '%s'", topic)
        await self.queue.put(AgentEvent("orchestrator", "working", f"Pipeline started for: {topic}"))

        # --- Phase 1: Research ---
        try:
            logger.info("[Orchestrator] Phase 1/3 — Researcher")
            await self.queue.put(AgentEvent("orchestrator", "working", "Phase 1/3 — Researcher starting …"))
            t0 = time.time()
            research_result = await self.researcher.run({"topic": topic, "keywords": keywords})
            brief = research_result["brief"]
            elapsed1 = time.time() - t0
            logger.info("[Orchestrator] Phase 1 done in %.1fs", elapsed1)
            await self.queue.put(AgentEvent("orchestrator", "working", f"Phase 1 done in {elapsed1:.0f}s — moving to Writer"))
        except Exception as exc:
            logger.error("[Orchestrator] Researcher FAILED: %s\n%s", exc, traceback.format_exc())
            await self.queue.put(AgentEvent("orchestrator", "error", f"Researcher failed: {exc}"))
            raise

        # --- Phase 2 & 3: Write → Edit (with feedback loop) ---
        revision_notes: str | None = None
        final_article: str | None = None
        draft: str = ""

        for attempt in range(1, settings.max_revisions + 2):  # +1 for initial attempt
            try:
                logger.info("[Orchestrator] Phase 2/3 — Writer (attempt %d)", attempt)
                await self.queue.put(AgentEvent("orchestrator", "working", f"Phase 2/3 — Writer (attempt {attempt}) starting …"))
                t0 = time.time()
                writer_result = await self.writer.run({
                    "topic": topic,
                    "brief": brief,
                    "revision_notes": revision_notes,
                })
                draft = writer_result["draft"]
                logger.info("[Orchestrator] Writer done in %.1fs", time.time() - t0)
            except Exception as exc:
                logger.error("[Orchestrator] Writer FAILED: %s\n%s", exc, traceback.format_exc())
                await self.queue.put(AgentEvent("orchestrator", "error", f"Writer failed: {exc}"))
                raise

            try:
                logger.info("[Orchestrator] Phase 3/3 — Editor (attempt %d)", attempt)
                await self.queue.put(AgentEvent("orchestrator", "working", f"Phase 3/3 — Editor (attempt {attempt}) starting …"))
                t0 = time.time()
                editor_result = await self.editor.run({
                    "draft": draft,
                    "keywords": keywords,
                })
                logger.info("[Orchestrator] Editor done in %.1fs", time.time() - t0)
            except Exception as exc:
                logger.error("[Orchestrator] Editor FAILED: %s\n%s", exc, traceback.format_exc())
                await self.queue.put(AgentEvent("orchestrator", "error", f"Editor failed: {exc}"))
                raise

            if editor_result.get("needs_revision") and attempt <= settings.max_revisions:
                revision_notes = editor_result.get("notes", "")
                logger.info("[Orchestrator] Editor requested revision: %s", revision_notes)
                await self.queue.put(
                    AgentEvent(
                        agent="orchestrator",
                        status="revision",
                        message=f"Revision {attempt}/{settings.max_revisions}: {revision_notes}",
                    )
                )
                continue

            final_article = editor_result.get("final_article", draft)
            break

        if final_article is None:
            logger.warning("[Orchestrator] Max revisions reached — using last draft as final")
            final_article = draft  # fallback after max revisions

        # --- Save to disk ---
        settings.output_dir.mkdir(parents=True, exist_ok=True)
        safe_name = "".join(c if c.isalnum() or c in " -_" else "" for c in topic)[:60]
        ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        filepath = settings.output_dir / f"{ts}_{safe_name}.md"
        filepath.write_text(final_article, encoding="utf-8")

        await self.queue.put(
            AgentEvent(
                agent="orchestrator",
                status="complete",
                message=f"Article saved to {filepath.name}",
            )
        )

        return final_article
