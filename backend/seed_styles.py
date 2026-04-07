#!/usr/bin/env python3
"""Seed the ChromaDB vector store with sample writing-style documents."""

from pathlib import Path

from app.config import settings
from app.tools.vectordb import vector_db

SAMPLES_DIR = settings.base_dir / "sample_styles"


def main() -> None:
    if not SAMPLES_DIR.exists():
        print(f"No samples directory at {SAMPLES_DIR}")
        return

    files = list(SAMPLES_DIR.glob("*.md"))
    if not files:
        print("No .md files found in sample_styles/")
        return

    for f in files:
        text = f.read_text(encoding="utf-8")
        doc_id = vector_db.add_style(text, metadata={"label": f.stem})
        print(f"[ingested] {f.name} → {doc_id}")

    print(f"\nDone. {len(files)} sample(s) ingested into ChromaDB.")


if __name__ == "__main__":
    main()
