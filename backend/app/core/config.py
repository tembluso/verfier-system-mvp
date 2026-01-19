"""
Application configuration settings.
"""
from pydantic_settings import BaseSettings
from typing import Optional
import os


class Settings(BaseSettings):
    # Application
    APP_NAME: str = "VERIFIER"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True

    # Security
    SECRET_KEY: str = "verifier-secret-key-change-in-production-2024"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 hours

    # Database
    DATABASE_URL: str = "sqlite+aiosqlite:///./verifier.db"

    # 2FA
    TWO_FA_ISSUER: str = "VERIFIER"

    # Content Analysis
    VIRALITY_THRESHOLD_HIGH: float = 70.0
    VIRALITY_THRESHOLD_MEDIUM: float = 40.0
    BOT_DETECTION_THRESHOLD: float = 0.7

    # Pagination
    DEFAULT_PAGE_SIZE: int = 20
    MAX_PAGE_SIZE: int = 100

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
