import os
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "Contact Form API"
    app_version: str = "1.0.0"
    debug: bool = True
    host: str = "0.0.0.0"
    port: int = 8000

    cors_origins: str = "http://localhost:8000,http://localhost:5173"

    rate_limit_max_requests: int = 5
    rate_limit_window_seconds: int = 60

    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_use_tls: bool = True
    owner_email: str = ""
    email_from: str = "noreply@example.com"

    openai_api_key: str = ""
    openai_base_url: str = "https://openrouter.ai/api/v1"
    openai_model: str = "nvidia/nemotron-3-ultra-550b-a55b:free"
    ai_enabled: bool = True
    ai_timeout_seconds: int = 15

    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/contact_form"
    test_database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/contact_form_test"
    db_pool_size: int = 10
    db_max_overflow: int = 20
    db_echo: bool = False

    storage_dir: str = "storage"
    log_dir: str = "storage/logs"
    metrics_dir: str = "storage/metrics"
    rate_limit_dir: str = "storage/rate_limit"

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def smtp_enabled(self) -> bool:
        return bool(self.smtp_host and self.smtp_username and self.smtp_password)

    @property
    def openai_configured(self) -> bool:
        return bool(self.openai_api_key) and self.ai_enabled

    @property
    def base_dir(self) -> Path:
        return Path(os.getcwd())

    @property
    def storage_path(self) -> Path:
        return self.base_dir / self.storage_dir

    @property
    def log_path(self) -> Path:
        return self.base_dir / self.log_dir

    @property
    def metrics_path(self) -> Path:
        return self.base_dir / self.metrics_dir

    @property
    def rate_limit_path(self) -> Path:
        return self.base_dir / self.rate_limit_dir


settings = Settings()
