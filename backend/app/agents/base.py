"""Base agent class with SSE event logging."""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from typing import Any


class AgentEvent:
    """Lightweight event emitted by agents during execution."""

    def __init__(self, agent: str, status: str, message: str) -> None:
        self.agent = agent
        self.status = status
        self.message = message
        self.timestamp = datetime.now(timezone.utc).isoformat()

    def to_dict(self) -> dict[str, str]:
        return {
            "agent": self.agent,
            "status": self.status,
            "message": self.message,
            "timestamp": self.timestamp,
        }


class BaseAgent:
    """Common behaviour shared by all agents."""

    name: str = "base"
    system_prompt: str = "You are a helpful assistant."

    def __init__(self, queue: asyncio.Queue | None = None) -> None:
        self.queue = queue  # SSE event queue

    async def emit(self, status: str, message: str) -> None:
        """Push an event to the SSE queue (if connected)."""
        if self.queue:
            evt = AgentEvent(agent=self.name, status=status, message=message)
            await self.queue.put(evt)

    async def run(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Override in subclasses."""
        raise NotImplementedError
