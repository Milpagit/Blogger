"""Web search tool using DuckDuckGo (free, no API key)."""

from __future__ import annotations

from dataclasses import dataclass

try:
    from ddgs import DDGS
except ImportError:
    from duckduckgo_search import DDGS  # fallback for older versions of duckduckgo-search package
    
from app.config import settings


@dataclass
class SearchResult:
    title: str
    url: str
    snippet: str


def search_web(query: str, max_results: int | None = None) -> list[SearchResult]:
    """Run a DuckDuckGo text search and return structured results."""
    n = max_results or settings.max_search_results
    with DDGS() as ddgs:
        raw = list(ddgs.text(query, max_results=n))
    return [
        SearchResult(title=r["title"], url=r["href"], snippet=r["body"])
        for r in raw
    ]
