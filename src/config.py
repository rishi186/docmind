import os
from dataclasses import dataclass, field
from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    groq_api_key: str = field(default_factory=lambda: os.getenv("GROQ_API_KEY", ""))
    default_model: str = field(default_factory=lambda: os.getenv("DEFAULT_MODEL", "llama-3.1-8b-instant"))
    max_tokens: int = field(default_factory=lambda: int(os.getenv("MAX_TOKENS", "2048")))
    temperature: float = field(default_factory=lambda: float(os.getenv("TEMPERATURE", "0.2")))

    embedding_model: str = field(default_factory=lambda: os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2"))
    embedding_device: str = field(default_factory=lambda: os.getenv("EMBEDDING_DEVICE", "cpu"))

    chroma_persist_dir: str = field(default_factory=lambda: os.getenv("CHROMA_PERSIST_DIR", "./chroma_db"))

    chunk_size: int = field(default_factory=lambda: int(os.getenv("CHUNK_SIZE", "500")))
    chunk_overlap: int = field(default_factory=lambda: int(os.getenv("CHUNK_OVERLAP", "50")))

    top_k: int = field(default_factory=lambda: int(os.getenv("TOP_K", "5")))
    mmr_fetch_k: int = field(default_factory=lambda: int(os.getenv("MMR_FETCH_K", "20")))
    use_hybrid: bool = field(default_factory=lambda: os.getenv("USE_HYBRID", "true").lower() == "true")

    memory_window: int = field(default_factory=lambda: int(os.getenv("MEMORY_WINDOW", "5")))

    app_name: str = "DocMind"
    app_version: str = "1.1.0"
    log_level: str = field(default_factory=lambda: os.getenv("LOG_LEVEL", "INFO"))

    @property
    def available_models(self):
        return [
            "llama-3.1-8b-instant",
            "llama-3.3-70b-versatile",
            "mixtral-8x7b-32768",
        ]


settings = Settings()


def validate_env():
    issues = []
    if not settings.groq_api_key:
        issues.append("GROQ_API_KEY is not set. The app will not be able to answer queries.")
    if settings.max_tokens < 1 or settings.max_tokens > 8192:
        issues.append(f"MAX_TOKENS={settings.max_tokens} is out of range (1-8192)")
    if settings.temperature < 0.0 or settings.temperature > 1.0:
        issues.append(f"TEMPERATURE={settings.temperature} is out of range (0.0-1.0)")
    if settings.chunk_size < 100 or settings.chunk_size > 2000:
        issues.append(f"CHUNK_SIZE={settings.chunk_size} is out of range (100-2000)")
    return issues
