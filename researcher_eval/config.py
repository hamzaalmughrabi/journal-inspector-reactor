"""
config.py — Central configuration for Scopus Researcher Evaluation System.
All settings loaded from environment variables / .env file.
"""
from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import List, Optional

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── Application ──────────────────────────────────────────────
    app_name: str = "Scopus Researcher Evaluation System"
    app_version: str = "1.0.0"
    debug: bool = False
    secret_key: str = "CHANGE_ME_IN_PRODUCTION"

    # ── Database (Supabase PostgreSQL) ───────────────────────────
    database_url: str = Field(
        default="postgresql+asyncpg://postgres:password@db.vunxmuacaxyimfmpevwm.supabase.co:5432/postgres",
        description="Async SQLAlchemy URL for Supabase PostgreSQL",
    )
    db_pool_size: int = 10
    db_max_overflow: int = 20

    # ── Redis ────────────────────────────────────────────────────
    redis_url: str = "redis://localhost:6379/0"
    cache_ttl_seconds: int = 604_800  # 7 days

    # ── Scopus API ───────────────────────────────────────────────
    scopus_keys_file: Path = BASE_DIR.parent / "keys.txt"
    scopus_base_url: str = "https://api.elsevier.com"
    scopus_rate_limit_sleep: float = 0.35  # seconds between requests per key
    scopus_retry_attempts: int = 3
    scopus_retry_backoff: float = 2.0
    scopus_timeout: float = 20.0
    # Optional: restrict author search to a specific institution AF-ID
    scopus_affiliation_id: Optional[str] = None  # e.g. "60042753"

    # ── SJR Journal Database ─────────────────────────────────────
    sjr_csv_path: Path = BASE_DIR.parent / "scimagojr 2024.csv"

    # ── Celery ───────────────────────────────────────────────────
    celery_broker_url: str = "redis://localhost:6379/1"
    celery_result_backend: str = "redis://localhost:6379/2"
    celery_worker_concurrency: int = 8
    celery_task_soft_time_limit: int = 300   # 5 min per task
    celery_task_time_limit: int = 600        # hard limit 10 min

    # ── LLM (LangChain) ─────────────────────────────────────────
    llm_enabled: bool = True
    llm_provider: str = "openai"          # "openai" | "gemini" | "ollama"
    openai_api_key: Optional[str] = None
    gemini_api_key: Optional[str] = None
    ollama_base_url: str = "http://localhost:11434"
    llm_model: str = "gpt-4o-mini"
    llm_max_tokens: int = 512
    llm_temperature: float = 0.3

    # ── Reports ──────────────────────────────────────────────────
    reports_dir: Path = BASE_DIR / "generated_reports"
    pdf_logo_path: Optional[Path] = None  # Optional university logo

    # ── Scoring Model Weights ────────────────────────────────────
    weight_h_index: float = 0.25
    weight_citations: float = 0.20
    weight_publications: float = 0.15
    weight_q1q2_ratio: float = 0.20
    weight_trend: float = 0.10
    weight_collaboration: float = 0.10

    @field_validator("scopus_keys_file", "sjr_csv_path", mode="before")
    @classmethod
    def resolve_path(cls, v: str) -> Path:
        return Path(v)

    @property
    def scopus_keys(self) -> List[str]:
        """Load and return valid Scopus API keys from keys file."""
        keys: List[str] = []
        path = self.scopus_keys_file
        if path.exists():
            for line in path.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if line and not line.startswith("#"):
                    keys.append(line)
        return keys

    @property
    def reports_dir_path(self) -> Path:
        self.reports_dir.mkdir(parents=True, exist_ok=True)
        return self.reports_dir


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()


# Convenience singleton
settings = get_settings()
