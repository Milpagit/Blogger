"""LLM service — lazy-loads llama-cpp-python models."""

from __future__ import annotations

import threading
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from llama_cpp import Llama

from app.config import settings


class LLMService:
    """Manages one or more .gguf models with lazy loading (thread-safe)."""

    def __init__(self) -> None:
        self._models: dict[str, "Llama"] = {}
        self._lock = threading.Lock()

    # ------------------------------------------------------------------
    def _load(self, model_name: str) -> "Llama":
        try:
            from llama_cpp import Llama  # lazy import — deferred until first use
        except ImportError as exc:
            raise RuntimeError(
                "llama-cpp-python is not installed. "
                "Run: pip install llama-cpp-python --prefer-binary "
                "--extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu"
            ) from exc
        path = settings.models_dir / model_name
        if not path.exists():
            raise FileNotFoundError(
                f"Model not found: {path}. Run `python download_models.py` first."
            )
        return Llama(
            model_path=str(path),
            n_ctx=settings.n_ctx,
            n_threads=settings.n_threads,
            verbose=False,
        )

    def get(self, model_name: str) -> "Llama":
        """Return a loaded model, loading it on first access."""
        if model_name not in self._models:
            with self._lock:
                if model_name not in self._models:
                    self._models[model_name] = self._load(model_name)
        return self._models[model_name]

    # Convenience accessors ------------------------------------------------
    @property
    def main(self) -> "Llama":
        return self.get(settings.main_model)

    @property
    def editor(self) -> "Llama":
        return self.get(settings.editor_model)

    # ------------------------------------------------------------------
    def generate(
        self,
        model_name: str,
        messages: list[dict[str, str]],
        *,
        max_tokens: int | None = None,
        temperature: float | None = None,
    ) -> str:
        """Chat-completion style generation. Returns the assistant text."""
        llm = self.get(model_name)
        resp = llm.create_chat_completion(
            messages=messages,
            max_tokens=max_tokens or settings.max_tokens,
            temperature=temperature or settings.temperature,
        )
        return resp["choices"][0]["message"]["content"]

    def available(self) -> dict[str, bool]:
        """Check which model files exist on disk."""
        return {
            name: (settings.models_dir / name).exists()
            for name in (settings.main_model, settings.editor_model)
        }


# Singleton ----------------------------------------------------------------
llm_service = LLMService()
