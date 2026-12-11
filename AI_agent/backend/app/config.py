from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(ROOT / ".env", Path(".env")),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: str = "local"
    demo_mode: str = "extractive"
    secret_key: str = "change-me-local-demo-secret-key-32chars"
    access_token_expire_minutes: int = 480

    database_url: str = f"sqlite:///{ROOT / 'backend' / 'storage' / 'app.db'}"

    embedding_provider: str = "hash"
    embedding_model: str = "all-MiniLM-L6-v2"
    embedding_dim: int = 384

    llm_provider: str = "extractive"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.2"

    storage_root: Path = ROOT / "backend" / "storage"
    bronze_dir: Path = ROOT / "backend" / "storage" / "bronze"
    quarantine_dir: Path = ROOT / "backend" / "storage" / "quarantine"
    max_upload_mb: int = 20

    cors_origins: str = "http://localhost:5173,http://localhost:3000"

    admin_password: str = "AdminDemo!234"
    analyst_password: str = "AnalystDemo!234"
    seed_reference_date: str = "2025-12-01"
    seed_random_seed: int = 42

    chunk_target_tokens: int = 220
    chunk_overlap_tokens: int = 30
    retrieval_k: int = 5

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def is_sqlite(self) -> bool:
        return self.database_url.startswith("sqlite")


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.storage_root.mkdir(parents=True, exist_ok=True)
    settings.bronze_dir.mkdir(parents=True, exist_ok=True)
    settings.quarantine_dir.mkdir(parents=True, exist_ok=True)
    return settings
