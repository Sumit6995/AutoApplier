"""Application configuration loaded from environment variables."""

from functools import lru_cache
from typing import List

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central settings for the Job Application Agent."""

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application
    app_name: str = "AI Job Application Agent"
    app_env: str = "development"
    debug: bool = True
    secret_key: str = Field(
        default="dev-secret-key-change-in-production-32c", min_length=16
    )
    encryption_key: str = Field(
        default="dev-encryption-key-change-me-32ch", min_length=16
    )

    # Database
    database_url: str = Field(
        default="sqlite+aiosqlite:///./job_agent.db"
    )
    postgres_user: str = "jobagent"
    postgres_password: str = "change-me-db-password"
    postgres_db: str = "job_agent"
    postgres_host: str = "localhost"
    postgres_port: int = 5432

    # JWT
    jwt_secret_key: str = Field(
        default="dev-jwt-secret-key-change-me-32ch", min_length=16
    )
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 60
    jwt_refresh_token_expire_days: int = 7

    # OpenAI
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    openai_embedding_model: str = "text-embedding-3-small"

    # Scheduler
    scheduler_enabled: bool = True
    default_search_interval_minutes: int = 30

    # Notifications
    telegram_bot_token: str = ""
    telegram_chat_id: str = ""
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from: str = "noreply@jobagent.local"
    desktop_notifications_enabled: bool = True

    # Playwright — never bypass CAPTCHA; always require confirmation before submit
    playwright_headless: bool = False
    playwright_slow_mo: int = 50
    apply_require_confirmation: bool = True

    # CORS
    cors_origins: str = "http://localhost:5173,http://localhost:3000"

    # Storage
    upload_dir: str = "./uploads"
    resume_dir: str = "./uploads/resumes"
    max_upload_size_mb: int = 10

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def is_production(self) -> bool:
        return self.app_env.lower() == "production"

    @field_validator("apply_require_confirmation")
    @classmethod
    def enforce_confirmation(cls, v: bool) -> bool:
        """Safety rail: confirmation before submit stays enabled."""
        if not v:
            # Still force True — never auto-submit without human approval
            return True
        return v


@lru_cache
def get_settings() -> Settings:
    """Cached settings singleton for dependency injection."""
    return Settings()
