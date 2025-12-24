"""
Configuration module for MemoryCore.
Uses pydantic-settings for type-safe configuration management.
"""

from functools import lru_cache
from typing import Optional

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Database
    database_url: str = Field(
        default="postgresql+asyncpg://memorycore:memorycore@localhost:5432/memorycore",
        description="PostgreSQL connection string",
    )
    database_pool_size: int = Field(default=5, ge=1, le=20)
    database_max_overflow: int = Field(default=10, ge=0, le=50)

    # API Configuration
    api_host: str = Field(default="0.0.0.0")
    api_port: int = Field(default=8000, ge=1, le=65535)
    api_debug: bool = Field(default=False)
    api_title: str = Field(default="MemoryCore API")
    api_version: str = Field(default="1.0.0")

    # Security
    secret_key: str = Field(
        default="your-super-secret-key-change-in-production",
        min_length=16,
    )
    api_key_header: str = Field(default="X-API-Key")
    access_token_expire_minutes: int = Field(default=30, ge=1)

    # Anthropic (Optional)
    anthropic_api_key: Optional[str] = Field(default=None)
    claude_model: str = Field(default="claude-3-sonnet-20240229")
    claude_max_tokens: int = Field(default=4096, ge=1, le=100000)

    # Embedding Service
    embedding_model: str = Field(default="all-MiniLM-L6-v2")
    embedding_dimension: int = Field(default=384)
    embedding_batch_size: int = Field(default=32, ge=1, le=128)

    # Memory Settings
    max_memories_per_user: int = Field(default=10000, ge=1)
    similarity_threshold: float = Field(default=0.7, ge=0.0, le=1.0)
    default_search_limit: int = Field(default=10, ge=1, le=100)

    # Logging
    log_level: str = Field(default="INFO")
    log_format: str = Field(
        default="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )

    @field_validator("log_level")
    @classmethod
    def validate_log_level(cls, v: str) -> str:
        """Validate log level is a valid Python logging level."""
        valid_levels = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
        upper_v = v.upper()
        if upper_v not in valid_levels:
            raise ValueError(f"Invalid log level: {v}. Must be one of {valid_levels}")
        return upper_v

    @property
    def is_claude_available(self) -> bool:
        """Check if Claude API is configured."""
        return self.anthropic_api_key is not None and len(self.anthropic_api_key) > 0


@lru_cache
def get_settings() -> Settings:
    """
    Get cached settings instance.
    Uses lru_cache to ensure settings are only loaded once.
    """
    return Settings()


# Export settings instance for convenience
settings = get_settings()
