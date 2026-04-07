"""FastAPI application — entry point."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.routers import content, style

# Configure logging for the whole app
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
    datefmt="%H:%M:%S",
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: ensure directories exist
    settings.models_dir.mkdir(parents=True, exist_ok=True)
    settings.output_dir.mkdir(parents=True, exist_ok=True)
    settings.db_dir.mkdir(parents=True, exist_ok=True)

    # Eagerly check which models are available (but don't load yet)
    from app.services.llm import llm_service

    status = llm_service.available()
    for name, exists in status.items():
        tag = "ready" if exists else "MISSING"
        print(f"  Model [{tag}]: {name}")

    yield


app = FastAPI(
    title="Blogger — Multi-Agent Content Agency",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url, "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(content.router)
app.include_router(style.router)


@app.get("/api/health")
async def health():
    from app.services.llm import llm_service

    return {"status": "ok", "models": llm_service.available()}
