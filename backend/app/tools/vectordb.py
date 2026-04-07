"""ChromaDB vector store for writing style examples (RAG)."""

from __future__ import annotations

import hashlib
import chromadb
from sentence_transformers import SentenceTransformer

from app.config import settings


class VectorDB:
    """Thin wrapper around a ChromaDB persistent collection."""

    def __init__(self) -> None:
        self._client: chromadb.ClientAPI | None = None
        self._collection: chromadb.Collection | None = None
        self._embedder: SentenceTransformer | None = None

    # -- lazy init ---------------------------------------------------------
    def _ensure(self) -> None:
        if self._client is None:
            settings.db_dir.mkdir(parents=True, exist_ok=True)
            self._client = chromadb.PersistentClient(path=str(settings.db_dir))
            self._collection = self._client.get_or_create_collection(
                name=settings.chroma_collection,
                metadata={"hnsw:space": "cosine"},
            )
        if self._embedder is None:
            self._embedder = SentenceTransformer(settings.embedding_model)

    # -- public API --------------------------------------------------------
    def add_style(self, text: str, metadata: dict | None = None) -> str:
        """Chunk *text* into ~500-char paragraphs and upsert into the collection.

        Returns the base document id.
        """
        self._ensure()
        doc_id = hashlib.sha256(text.encode()).hexdigest()[:12]
        chunks = self._chunk(text)
        ids = [f"{doc_id}_{i}" for i in range(len(chunks))]
        embeddings = self._embedder.encode(chunks).tolist()
        metas = [metadata or {} for _ in chunks]
        self._collection.upsert(
            ids=ids,
            documents=chunks,
            embeddings=embeddings,
            metadatas=metas,
        )
        return doc_id

    def query_style(self, topic: str, n_results: int = 3) -> list[str]:
        """Return the most relevant style chunks for *topic*."""
        self._ensure()
        if self._collection.count() == 0:
            return []
        embedding = self._embedder.encode([topic]).tolist()
        results = self._collection.query(
            query_embeddings=embedding,
            n_results=min(n_results, self._collection.count()),
        )
        return results["documents"][0] if results["documents"] else []

    def list_styles(self) -> list[dict]:
        """Return a summary of stored documents."""
        self._ensure()
        data = self._collection.get(limit=100)
        seen: dict[str, int] = {}
        for doc_id in data["ids"]:
            base = doc_id.rsplit("_", 1)[0]
            seen[base] = seen.get(base, 0) + 1
        return [{"id": k, "chunks": v} for k, v in seen.items()]

    # -- helpers -----------------------------------------------------------
    @staticmethod
    def _chunk(text: str, max_len: int = 500) -> list[str]:
        """Split text into chunks of roughly *max_len* characters on paragraph boundaries."""
        paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
        chunks: list[str] = []
        current = ""
        for para in paragraphs:
            if len(current) + len(para) + 2 > max_len and current:
                chunks.append(current)
                current = para
            else:
                current = f"{current}\n\n{para}".strip() if current else para
        if current:
            chunks.append(current)
        return chunks or [text[:max_len]]


# Singleton ----------------------------------------------------------------
vector_db = VectorDB()
