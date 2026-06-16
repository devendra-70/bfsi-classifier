# config/settings.py

from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import SecretStr
from typing import List


class Settings(BaseSettings):
    """
    Centralized configuration management.
    Validates environment variables at startup to prevent runtime failures.
    """
    # Infrastructure
    ENV: str = "local"  # local | staging | prod
    DATABASE_URL: str  # e.g., postgresql://user:pass@postgres:5432/bfsidb
    REDIS_URL: str  # e.g., redis://redis:6379/0
    ENCRYPTION_KEY: SecretStr  # High-entropy secret for pgcrypto

    # Application Settings
    API_PORT: int = 8000
    CORS_ORIGINS: List[str] = ["http://localhost", "https://yourdomain.com"]
    JWT_SECRET: SecretStr  # Secret for token signing
    JWT_EXPIRE_MINUTES: int = 720

    # Security & Throttling
    RATE_LIMIT_IP_PER_MIN: int = 100000
    RATE_LIMIT_USER_PER_DAY: int = 5
    IDEMPOTENCY_TTL_HOURS: int = 24

    # AI & LLM Integration
    VLLM_BASE_URL: str = "http://localhost:8000/v1"
    VLLM_API_KEY: SecretStr
    DEFAULT_MODEL: str = "Qwen2.5-7B-Instruct"
    CONFIDENCE_THRESHOLD: float = 0.75
    PII_MASKING_STRICT_MODE: bool = True

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore"
    )


settings = Settings()