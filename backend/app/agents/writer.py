"""Writer agent — drafts an article using research data + writing style from ChromaDB."""

from __future__ import annotations

import asyncio
import logging
import time
import traceback
from typing import Any

from app.agents.base import BaseAgent
from app.config import settings
from app.services.llm import llm_service
from app.tools.vectordb import vector_db

logger = logging.getLogger(__name__)


SYSTEM_PROMPT = """\
You are a professional blog writer. You will receive:
1. A research brief with facts and sources.
2. Examples of the user's preferred writing style.

Using both inputs, write a complete, engaging blog article on the given topic.
Follow the style examples closely (tone, sentence length, vocabulary).
Include references where appropriate. Use markdown formatting.
"""


class WriterAgent(BaseAgent):
    name = "writer"
    system_prompt = SYSTEM_PROMPT

    async def run(self, payload: dict[str, Any]) -> dict[str, Any]:
        topic: str = payload["topic"]
        brief: str = payload["brief"]
        revision_notes: str | None = payload.get("revision_notes")

        # 1. RAG — fetch style examples from ChromaDB
        try:
            logger.info("[Writer] Querying ChromaDB for style examples (topic: %s)", topic)
            await self.emit("working", "Retrieving writing-style examples from ChromaDB …")
            t0 = time.time()
            style_chunks = await asyncio.to_thread(vector_db.query_style, topic)
            logger.info("[Writer] ChromaDB query done in %.1fs — %d chunks", time.time() - t0, len(style_chunks))
        except Exception as exc:
            logger.error("[Writer] ChromaDB query FAILED: %s\n%s", exc, traceback.format_exc())
            await self.emit("error", f"ChromaDB failed: {exc}")
            style_chunks = []

        style_block = (
            "\n---\n".join(style_chunks)
            if style_chunks
            else "(No style examples stored yet — use your best judgment.)"
        )
        await self.emit(
            "working",
            f"Found {len(style_chunks)} style reference(s)"
            if style_chunks
            else "No style references found — writing with default tone",
        )

        # 2. Build prompt
        user_msg = (
            f"# Topic\n{topic}\n\n"
            f"# Research Brief\n{brief}\n\n"
            f"# Writing-Style Examples\n{style_block}\n\n"
        )
        if revision_notes:
            user_msg += f"# Editor Feedback (please address these)\n{revision_notes}\n\n"
            await self.emit("working", "Applying editor feedback to revision …")

        user_msg += "Write the full blog article in Markdown."
        logger.info("[Writer] Prompt built — %d chars total", len(user_msg))

        # 3. LLM call
        try:
            logger.info("[Writer] Calling LLM to draft article (model: %s, max_tokens: %d) …", settings.main_model, settings.max_tokens)
            await self.emit("working", "Calling LLM to write article — this may take 2-5 min on CPU …")
            t0 = time.time()
            draft = await asyncio.to_thread(
                llm_service.generate,
                settings.main_model,
                [
                    {"role": "system", "content": self.system_prompt},
                    {"role": "user", "content": user_msg},
                ],
                max_tokens=settings.max_tokens,
            )
            elapsed = time.time() - t0
            logger.info("[Writer] LLM done in %.1fs — draft length: %d chars", elapsed, len(draft))
            await self.emit("working", f"Draft generated in {elapsed:.0f}s ({len(draft)} chars)")
        except Exception as exc:
            logger.error("[Writer] LLM call FAILED: %s\n%s", exc, traceback.format_exc())
            await self.emit("error", f"LLM failed: {exc}")
            raise

        await self.emit("done", "Draft complete")
        return {"draft": draft}
