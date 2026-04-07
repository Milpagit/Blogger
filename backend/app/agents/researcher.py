"""Researcher agent — searches the web for information on a topic."""

from __future__ import annotations

import asyncio
import logging
import time
import traceback
from typing import Any

from app.agents.base import BaseAgent
from app.config import settings
from app.services.llm import llm_service
from app.tools.search import search_web

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """\
You are a research analyst. Given a topic, you will receive web search results.
Your job is to synthesize the information into a structured research brief that includes:
- Key facts and statistics
- Main trends or arguments
- Source URLs for attribution

Write the brief in clear, factual language. Do NOT write the final article — only the research summary.
"""


class ResearcherAgent(BaseAgent):
    name = "researcher"
    system_prompt = SYSTEM_PROMPT

    async def run(self, payload: dict[str, Any]) -> dict[str, Any]:
        topic: str = payload["topic"]
        keywords: list[str] = payload.get("keywords", [])

        # 1. Web search
        try:
            logger.info("[Researcher] Starting web search for: %s", topic)
            await self.emit("working", f"Searching the web for: {topic}")
            query = f"{topic} {' '.join(keywords)}".strip()
            t0 = time.time()
            results = await asyncio.to_thread(search_web, query)
            logger.info("[Researcher] Web search done in %.1fs — %d results", time.time() - t0, len(results))
        except Exception as exc:
            logger.error("[Researcher] Web search FAILED: %s\n%s", exc, traceback.format_exc())
            await self.emit("error", f"Web search failed: {exc}")
            raise

        sources = [{"title": r.title, "url": r.url, "snippet": r.snippet} for r in results]
        await self.emit("working", f"Found {len(sources)} sources")

        if not sources:
            logger.warning("[Researcher] No sources found — DuckDuckGo may be rate-limiting")
            await self.emit("working", "Warning: no search results — proceeding with topic knowledge only")

        # 2. Build prompt with search results
        search_block = "\n\n".join(
            f"**{s['title']}** ({s['url']})\n{s['snippet']}" for s in sources
        ) or "No search results available."
        user_msg = (
            f"Topic: {topic}\n\n"
            f"Web search results:\n{search_block}\n\n"
            "Produce a structured research brief with key facts, statistics, and source URLs."
        )

        # 3. LLM call
        try:
            logger.info("[Researcher] Calling LLM to synthesize brief (model: %s) …", settings.main_model)
            await self.emit("working", "Calling LLM to synthesize research brief — this may take 1-3 min on CPU …")
            t0 = time.time()
            brief = await asyncio.to_thread(
                llm_service.generate,
                settings.main_model,
                [
                    {"role": "system", "content": self.system_prompt},
                    {"role": "user", "content": user_msg},
                ],
            )
            elapsed = time.time() - t0
            logger.info("[Researcher] LLM done in %.1fs — brief length: %d chars", elapsed, len(brief))
            await self.emit("working", f"Brief generated in {elapsed:.0f}s ({len(brief)} chars)")
        except Exception as exc:
            logger.error("[Researcher] LLM call FAILED: %s\n%s", exc, traceback.format_exc())
            await self.emit("error", f"LLM failed: {exc}")
            raise

        await self.emit("done", "Research complete")
        return {"brief": brief, "sources": sources}
