"""Pydantic models for API request / response schemas."""

from __future__ import annotations

from pydantic import BaseModel, Field


class GenerateRequest(BaseModel):
    topic: str = Field(..., min_length=3, max_length=500, description="The content topic")
    keywords: list[str] = Field(default_factory=list, description="Optional SEO keywords")


class GenerateResponse(BaseModel):
    task_id: str


class AgentEventSchema(BaseModel):
    agent: str
    status: str
    message: str
    timestamp: str


class StyleUploadRequest(BaseModel):
    text: str = Field(..., min_length=10, description="Writing-style sample text")
    label: str = Field(default="", description="Optional label for the sample")


class StyleInfo(BaseModel):
    id: str
    chunks: int


class ResultResponse(BaseModel):
    task_id: str
    status: str  # "pending" | "complete" | "error"
    article: str | None = None
