"""Text analysis helpers for the Editor agent."""

from __future__ import annotations

import re
from dataclasses import dataclass, field


@dataclass
class TextReport:
    word_count: int = 0
    sentence_count: int = 0
    avg_words_per_sentence: float = 0.0
    long_sentences: list[str] = field(default_factory=list)
    keyword_hits: dict[str, int] = field(default_factory=dict)
    issues: list[str] = field(default_factory=list)


def _sentences(text: str) -> list[str]:
    """Naive sentence splitter (avoids needing spaCy model at import time)."""
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]


def count_words(text: str) -> int:
    return len(text.split())


def detect_long_sentences(text: str, threshold: int = 40) -> list[str]:
    """Return sentences with more than *threshold* words."""
    return [s for s in _sentences(text) if len(s.split()) > threshold]


def check_seo_keywords(text: str, keywords: list[str]) -> dict[str, int]:
    """Count occurrences of each keyword (case-insensitive)."""
    lower = text.lower()
    return {kw: lower.count(kw.lower()) for kw in keywords}


def full_report(text: str, keywords: list[str] | None = None) -> TextReport:
    """Produce a comprehensive quality report."""
    sents = _sentences(text)
    wc = count_words(text)
    long = detect_long_sentences(text)

    issues: list[str] = []
    if wc < 300:
        issues.append(f"Article too short ({wc} words, minimum recommended: 300).")
    if long:
        issues.append(
            f"{len(long)} sentence(s) exceed 40 words — consider splitting them."
        )

    kw_hits = check_seo_keywords(text, keywords) if keywords else {}
    missing = [k for k, v in kw_hits.items() if v == 0]
    if missing:
        issues.append(f"Missing SEO keywords: {', '.join(missing)}.")

    return TextReport(
        word_count=wc,
        sentence_count=len(sents),
        avg_words_per_sentence=round(wc / max(len(sents), 1), 1),
        long_sentences=long,
        keyword_hits=kw_hits,
        issues=issues,
    )
