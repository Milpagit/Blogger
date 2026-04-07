"""Editor agent — reviews and refines an article draft."""

from __future__ import annotations

import asyncio
import logging
import time
import traceback
from typing import Any

from app.agents.base import BaseAgent
from app.config import settings
from app.services.llm import llm_service
from app.tools.text_analysis import full_report

logger = logging.getLogger(__name__)


SYSTEM_PROMPT = """\
You are a meticulous blog editor. You will receive a draft article and a quality report.

Your tasks:
1. Fix grammar, spelling, and awkward phrasing.
2. Ensure the article is well-structured (intro, body, conclusion).
3. Address any issues listed in the quality report.
4. Make sure the tone is professional yet engaging.

If the draft has critical problems (factual inaccuracy, missing sections, very poor quality),
respond with EXACTLY this JSON on the first line:
{"needs_revision": true, "notes": "<short description of what must change>"}

Otherwise, output the polished article in Markdown.
"""


class EditorAgent(BaseAgent):
    name = "editor"
    system_prompt = SYSTEM_PROMPT

    async def run(self, payload: dict[str, Any]) -> dict[str, Any]:
        draft: str = payload["draft"]
        keywords: list[str] = payload.get("keywords", [])

        # 1. Automated text analysis
        await self.emit("working", "Running quality analysis …")
        report = await asyncio.to_thread(full_report, draft, keywords)

        report_block = (
            f"Word count: {report.word_count}\n"
            f"Sentences: {report.sentence_count}\n"
            f"Avg words/sentence: {report.avg_words_per_sentence}\n"
        )
        if report.keyword_hits:
            report_block += "Keyword hits: " + ", ".join(
                f"{k}={v}" for k, v in report.keyword_hits.items()
            ) + "\n"
        if report.issues:
            report_block += "Issues:\n" + "\n".join(f"- {i}" for i in report.issues)

        await self.emit(
            "working",
            f"Analysis: {report.word_count} words, {len(report.issues)} issue(s)",
        )

        # 2. LLM call
        user_msg = (
            f"# Draft Article\n{draft}\n\n"
            f"# Quality Report\n{report_block}\n\n"
            "Edit the article or request a revision as described in your instructions."
        )

        try:
            logger.info("[Editor] Calling LLM to polish article (model: %s) …", settings.editor_model)
            await self.emit("working", "Calling LLM to review and polish — this may take 1-3 min on CPU …")
            t0 = time.time()
            result = await asyncio.to_thread(
                llm_service.generate,
                settings.editor_model,
                [
                    {"role": "system", "content": self.system_prompt},
                    {"role": "user", "content": user_msg},
                ],
                max_tokens=settings.max_tokens,
            )
            elapsed = time.time() - t0
            logger.info("[Editor] LLM done in %.1fs — result length: %d chars", elapsed, len(result))
            await self.emit("working", f"Review done in {elapsed:.0f}s")
        except Exception as exc:
            logger.error("[Editor] LLM call FAILED: %s\n%s", exc, traceback.format_exc())
            await self.emit("error", f"LLM failed: {exc}")
            raise

        # 3. Check for revision request
        import json

        first_line = result.strip().split("\n", 1)[0]
        try:
            parsed = json.loads(first_line)
            if parsed.get("needs_revision"):
                await self.emit("revision", parsed.get("notes", "Unspecified issues"))
                return {"needs_revision": True, "notes": parsed["notes"]}
        except (json.JSONDecodeError, AttributeError):
            pass

        await self.emit("done", "Editing complete")
        return {"needs_revision": False, "final_article": result}
