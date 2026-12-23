"""Centralized environment-driven configuration for CareerIQ."""
from __future__ import annotations

import os
import secrets
from functools import lru_cache
from pathlib import Path
from typing import List

from dotenv import load_dotenv
from pydantic import BaseModel, Field

BASE_DIR = Path(__file__).resolve().parents[2]
PROJECT_ROOT = BASE_DIR.parent

# Load .env from project root or backend directory if present
for env_candidate in (PROJECT_ROOT / ".env", BASE_DIR / ".env"):
    if env_candidate.exists():
        load_dotenv(env_candidate, override=False)


def _bool_env(name: str, default: bool = False) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _int_env(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None or raw.strip() == "":
        return default
    return int(raw)


def _float_env(name: str, default: float) -> float:
    raw = os.getenv(name)
    if raw is None or raw.strip() == "":
        return default
    return float(raw)


def _list_env(name: str, default: List[str]) -> List[str]:
    raw = os.getenv(name)
    if not raw or not raw.strip():
        return default
    return [item.strip() for item in raw.split(",") if item.strip()]


class MatchingWeights(BaseModel):
    """Configurable weighted scoring model for semantic job matching."""

    semantic: float = Field(default=0.35, ge=0.0, le=1.0)
    skills: float = Field(default=0.30, ge=0.0, le=1.0)
    experience: float = Field(default=0.15, ge=0.0, le=1.0)
    education: float = Field(default=0.10, ge=0.0, le=1.0)
    preferences: float = Field(default=0.10, ge=0.0, le=1.0)

    def normalized(self) -> "MatchingWeights":
        total = self.semantic + self.skills + self.experience + self.education + self.preferences
        if total <= 0:
            return MatchingWeights()
        return MatchingWeights(
            semantic=round(self.semantic / total, 4),
            skills=round(self.skills / total, 4),
            experience=round(self.experience / total, 4),
            education=round(self.education / total, 4),
            preferences=round(self.preferences / total, 4),
        )


class Settings(BaseModel):
    """Application settings loaded from environment variables."""

    app_name: str = Field(default_factory=lambda: os.getenv("APP_NAME", "CareerIQ"))
    app_env: str = Field(default_factory=lambda: os.getenv("APP_ENV", "development"))
    debug: bool = Field(default_factory=lambda: _bool_env("DEBUG", True))
    api_prefix: str = Field(default_factory=lambda: os.getenv("API_PREFIX", "/api"))
    frontend_url: str = Field(default_factory=lambda: os.getenv("FRONTEND_URL", "http://localhost:5173"))
    cors_origins: List[str] = Field(
        default_factory=lambda: _list_env(
            "CORS_ORIGINS",
            ["http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:3000"],
        )
    )

    # Security & JWT
    jwt_secret_key: str = Field(
        default_factory=lambda: os.getenv("JWT_SECRET_KEY")
        or (
            "dev-ephemeral-" + secrets.token_urlsafe(32)
            if os.getenv("APP_ENV", "development") != "production"
            else ""
        )
    )
    jwt_algorithm: str = Field(default_factory=lambda: os.getenv("JWT_ALGORITHM", "HS256"))
    access_token_expire_minutes: int = Field(
        default_factory=lambda: _int_env("ACCESS_TOKEN_EXPIRE_MINUTES", 30)
    )
    refresh_token_expire_days: int = Field(
        default_factory=lambda: _int_env("REFRESH_TOKEN_EXPIRE_DAYS", 7)
    )
    rate_limit_requests_per_minute: int = Field(
        default_factory=lambda: _int_env("RATE_LIMIT_REQUESTS_PER_MINUTE", 120)
    )

    # Database
    mongodb_uri: str = Field(default_factory=lambda: os.getenv("MONGODB_URI", "mongodb://localhost:27017"))
    mongodb_db_name: str = Field(default_factory=lambda: os.getenv("MONGODB_DB_NAME", "careeriq"))
    allow_local_mongo_fallback: bool = Field(
        default_factory=lambda: _bool_env("ALLOW_LOCAL_MONGO_FALLBACK", True)
    )
    local_mongo_store_path: str = Field(
        default_factory=lambda: os.getenv(
            "LOCAL_MONGO_STORE_PATH", str(BASE_DIR / "data" / "local_store" / "careeriq_store.json")
        )
    )

    # File uploads
    upload_dir: str = Field(
        default_factory=lambda: os.getenv("UPLOAD_DIR", str(BASE_DIR / "data" / "uploads"))
    )
    max_upload_size_mb: int = Field(default_factory=lambda: _int_env("MAX_UPLOAD_SIZE_MB", 5))

    # Demo Seed Configuration
    seed_demo_data: bool = Field(default_factory=lambda: _bool_env("SEED_DEMO_DATA", True))
    demo_admin_email: str = Field(
        default_factory=lambda: os.getenv("DEMO_ADMIN_EMAIL", "admin@careeriq.dev")
    )
    demo_admin_password: str = Field(
        default_factory=lambda: os.getenv("DEMO_ADMIN_PASSWORD", "AdminDemo!2026")
    )
    demo_user_email: str = Field(
        default_factory=lambda: os.getenv("DEMO_USER_EMAIL", "alex.morgan@careeriq.dev")
    )
    demo_user_password: str = Field(
        default_factory=lambda: os.getenv("DEMO_USER_PASSWORD", "CareerDemo!2026")
    )

    # AI / ML
    embedding_provider: str = Field(default_factory=lambda: os.getenv("EMBEDDING_PROVIDER", "auto"))
    embedding_model_name: str = Field(
        default_factory=lambda: os.getenv("EMBEDDING_MODEL_NAME", "all-MiniLM-L6-v2")
    )
    embedding_dimension: int = Field(default_factory=lambda: _int_env("EMBEDDING_DIMENSION", 384))
    match_weight_semantic: float = Field(default_factory=lambda: _float_env("MATCH_WEIGHT_SEMANTIC", 0.35))
    match_weight_skills: float = Field(default_factory=lambda: _float_env("MATCH_WEIGHT_SKILLS", 0.30))
    match_weight_experience: float = Field(
        default_factory=lambda: _float_env("MATCH_WEIGHT_EXPERIENCE", 0.15)
    )
    match_weight_education: float = Field(default_factory=lambda: _float_env("MATCH_WEIGHT_EDUCATION", 0.10))
    match_weight_preferences: float = Field(
        default_factory=lambda: _float_env("MATCH_WEIGHT_PREFERENCES", 0.10)
    )

    # LLM Provider
    llm_provider: str = Field(default_factory=lambda: os.getenv("LLM_PROVIDER", "local"))
    gemini_api_key: str = Field(default_factory=lambda: os.getenv("GEMINI_API_KEY", ""))
    gemini_model: str = Field(default_factory=lambda: os.getenv("GEMINI_MODEL", "gemini-2.0-flash"))
    openai_api_key: str = Field(default_factory=lambda: os.getenv("OPENAI_API_KEY", ""))
    openai_model: str = Field(default_factory=lambda: os.getenv("OPENAI_MODEL", "gpt-4o-mini"))

    # Job Ingestion
    enable_external_job_sync: bool = Field(
        default_factory=lambda: _bool_env("ENABLE_EXTERNAL_JOB_SYNC", False)
    )
    adzuna_app_id: str = Field(default_factory=lambda: os.getenv("ADZUNA_APP_ID", ""))
    adzuna_app_key: str = Field(default_factory=lambda: os.getenv("ADZUNA_APP_KEY", ""))
    adzuna_country: str = Field(default_factory=lambda: os.getenv("ADZUNA_COUNTRY", "us"))

    # Email
    email_provider: str = Field(default_factory=lambda: os.getenv("EMAIL_PROVIDER", "console"))
    smtp_host: str = Field(default_factory=lambda: os.getenv("SMTP_HOST", ""))
    smtp_port: int = Field(default_factory=lambda: _int_env("SMTP_PORT", 587))
    smtp_username: str = Field(default_factory=lambda: os.getenv("SMTP_USERNAME", ""))
    smtp_password: str = Field(default_factory=lambda: os.getenv("SMTP_PASSWORD", ""))
    email_from: str = Field(default_factory=lambda: os.getenv("EMAIL_FROM", "noreply@careeriq.dev"))

    @property
    def matching_weights(self) -> MatchingWeights:
        return MatchingWeights(
            semantic=self.match_weight_semantic,
            skills=self.match_weight_skills,
            experience=self.match_weight_experience,
            education=self.match_weight_education,
            preferences=self.match_weight_preferences,
        ).normalized()

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_size_mb * 1024 * 1024

    def validate_production(self) -> None:
        if self.app_env.lower() == "production":
            if not self.jwt_secret_key or len(self.jwt_secret_key) < 32:
                raise RuntimeError(
                    "JWT_SECRET_KEY must be set to a strong secret (>= 32 chars) in production."
                )
            if self.allow_local_mongo_fallback:
                raise RuntimeError(
                    "ALLOW_LOCAL_MONGO_FALLBACK must be false in production."
                )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    settings = Settings()
    Path(settings.upload_dir).mkdir(parents=True, exist_ok=True)
    Path(settings.local_mongo_store_path).parent.mkdir(parents=True, exist_ok=True)
    return settings
