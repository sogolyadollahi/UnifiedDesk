from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


# config.py -> core -> app -> backend -> repository root
REPOSITORY_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    APP_NAME: str = "UnifiedDesk"
    APP_VERSION: str = "0.1.0"
    DEBUG: bool = False
    ENABLE_DEMO_TOOLS: bool = False
    API_PREFIX: str = "/api/v1"

    DATABASE_URL: str = (
        "postgresql+asyncpg://unifieddesk:unifieddesk@localhost:5432/unifieddesk"
    )
    SECRET_KEY: str = "local-development-only-change-this-value"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    AI_PROVIDER: str = "mock"
    ANTHROPIC_API_KEY: str | None = None
    ANTHROPIC_MODEL: str = "claude-haiku-4-5-20251001"

    TELEGRAM_BOT_TOKEN: str | None = None
    TELEGRAM_WEBHOOK_SECRET: str | None = None

    model_config = SettingsConfigDict(
        env_file=REPOSITORY_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
