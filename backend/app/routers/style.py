"""Style management endpoints — upload and list writing-style samples."""

from __future__ import annotations

from fastapi import APIRouter, UploadFile, File

from app.schemas import StyleUploadRequest, StyleInfo
from app.tools.vectordb import vector_db

router = APIRouter(prefix="/api/style", tags=["style"])


@router.post("/upload")
async def upload_style(req: StyleUploadRequest) -> dict:
    """Ingest a writing-style sample into ChromaDB."""
    metadata = {"label": req.label} if req.label else {}
    doc_id = vector_db.add_style(req.text, metadata)
    return {"id": doc_id, "message": "Style ingested successfully"}


@router.post("/upload-file")
async def upload_style_file(file: UploadFile = File(...)) -> dict:
    """Ingest a writing-style sample from a text/markdown file."""
    content = (await file.read()).decode("utf-8")
    if len(content) < 10:
        from fastapi import HTTPException

        raise HTTPException(status_code=400, detail="File too short (min 10 chars)")
    metadata = {"label": file.filename or ""}
    doc_id = vector_db.add_style(content, metadata)
    return {"id": doc_id, "filename": file.filename, "message": "Style ingested successfully"}


@router.get("/list", response_model=list[StyleInfo])
async def list_styles() -> list[StyleInfo]:
    """List all ingested writing-style documents."""
    return [StyleInfo(**s) for s in vector_db.list_styles()]
