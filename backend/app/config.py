from pathlib import Path
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Paths
    base_dir: Path = Path(__file__).resolve().parent.parent.parent
    models_dir: Path = base_dir / "models"
    db_dir: Path = base_dir / "db_vectorial"
    output_dir: Path = base_dir / "output"

    # Model filenames (inside models_dir)
    main_model: str = "llama-3.2-3b-instruct-q4_k_m.gguf"
    editor_model: str = "phi-3-mini-4k-instruct-q4_k_m.gguf"

    # LLM generation params
    n_ctx: int = 4096
    n_threads: int = 4
    max_tokens: int = 2048
    temperature: float = 0.7

    # ChromaDB
    chroma_collection: str = "writing_styles"
    embedding_model: str = "all-MiniLM-L6-v2"

    # Search
    max_search_results: int = 5

    # Editor feedback loop
    max_revisions: int = 2

    # CORS
    frontend_url: str = "http://localhost:3000"

    model_config = {"env_prefix": "BLOGGER_"}


settings = Settings()
