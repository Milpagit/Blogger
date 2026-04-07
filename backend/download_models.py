#!/usr/bin/env python3
"""Download recommended .gguf models from HuggingFace Hub."""

from huggingface_hub import hf_hub_download

from app.config import settings

MODELS = [
    {
        "repo_id": "bartowski/Llama-3.2-3B-Instruct-GGUF",
        "filename": "Llama-3.2-3B-Instruct-Q4_K_M.gguf",
        "local_name": settings.main_model,
    },
    {
        "repo_id": "bartowski/Phi-3-mini-4k-instruct-GGUF",
        "filename": "Phi-3-mini-4k-instruct-Q4_K_M.gguf",
        "local_name": settings.editor_model,
    },
]


def main() -> None:
    settings.models_dir.mkdir(parents=True, exist_ok=True)

    for m in MODELS:
        dest = settings.models_dir / m["local_name"]
        if dest.exists():
            print(f"[skip] {m['local_name']} already exists")
            continue

        print(f"[download] {m['repo_id']} / {m['filename']} ...")
        path = hf_hub_download(
            repo_id=m["repo_id"],
            filename=m["filename"],
            local_dir=str(settings.models_dir),
        )
        # hf_hub_download may use a different name; rename to our expected name
        from pathlib import Path

        downloaded = Path(path)
        if downloaded.name != m["local_name"]:
            downloaded.rename(dest)
        print(f"[done] saved as {dest}")

    print("\nAll models ready.")


if __name__ == "__main__":
    main()
