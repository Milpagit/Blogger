"""Content generation endpoints — POST /generate, GET /stream, GET /result."""

from __future__ import annotations

import asyncio
import json
import logging
import traceback
import uuid

from fastapi import APIRouter, HTTPException
from sse_starlette.sse import EventSourceResponse

from app.schemas import GenerateRequest, GenerateResponse, ResultResponse
from app.services.orchestrator import ContentPipeline

router = APIRouter(prefix="/api", tags=["content"])
logger = logging.getLogger(__name__)


# In-memory task store (single-user local app)
_tasks: dict[str, dict] = {}


@router.post("/generate", response_model=GenerateResponse)
async def generate(req: GenerateRequest) -> GenerateResponse:
    """Start the content generation pipeline in the background."""
    task_id = uuid.uuid4().hex[:12]
    queue: asyncio.Queue = asyncio.Queue()

    _tasks[task_id] = {
        "queue": queue,
        "status": "running",
        "article": None,
    }

    async def _run() -> None:
        try:
            logger.info("[Router] Task %s started for topic: %s", task_id, req.topic)
            pipeline = ContentPipeline(task_id, queue)
            article = await pipeline.run(req.topic, req.keywords)
            _tasks[task_id]["article"] = article
            _tasks[task_id]["status"] = "complete"
            logger.info("[Router] Task %s COMPLETED successfully", task_id)
        except Exception as exc:
            logger.error("[Router] Task %s FAILED: %s\n%s", task_id, exc, traceback.format_exc())
            _tasks[task_id]["status"] = "error"
            _tasks[task_id]["article"] = str(exc)
            from app.agents.base import AgentEvent

            await queue.put(
                AgentEvent(agent="orchestrator", status="error", message=f"Pipeline error: {exc}")
            )
        finally:
            await queue.put(None)  # sentinel to close SSE

    asyncio.create_task(_run())
    return GenerateResponse(task_id=task_id)


@router.get("/stream/{task_id}")
async def stream(task_id: str) -> EventSourceResponse:
    """SSE endpoint that streams agent events for a given task."""
    if task_id not in _tasks:
        raise HTTPException(status_code=404, detail="Task not found")

    queue: asyncio.Queue = _tasks[task_id]["queue"]

    async def _event_gen():
        while True:
            event = await queue.get()
            if event is None:
                break
            yield {"event": "agent", "data": json.dumps(event.to_dict())}
        yield {"event": "done", "data": json.dumps({"task_id": task_id})}

    return EventSourceResponse(_event_gen())


@router.get("/result/{task_id}", response_model=ResultResponse)
async def result(task_id: str) -> ResultResponse:
    """Get the final article for a completed task."""
    if task_id not in _tasks:
        raise HTTPException(status_code=404, detail="Task not found")
    task = _tasks[task_id]
    return ResultResponse(
        task_id=task_id,
        status=task["status"],
        article=task["article"],
    )
