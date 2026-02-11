"""
Configuration management using Pydantic Settings
"""
from functools import lru_cache
from typing import Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application configuration settings"""

    # Webhook Security
    webhook_secret: str = Field(
        ...,
        description="Shared secret for HMAC signature verification"
    )

    # WhatsApp API Configuration
    whatsapp_api_url: str = Field(
        ...,
        description="URL of the WhatsApp API service"
    )
    whatsapp_api_key: Optional[str] = Field(
        default=None,
        description="API key for WhatsApp service authentication (if required)"
    )
    default_recipient: str = Field(
        ...,
        description="Default WhatsApp recipient number in E.164 format"
    )

    # Application Configuration
    environment: str = Field(
        default="development",
        description="Application environment (development/production)"
    )
    log_level: str = Field(
        default="INFO",
        description="Logging level (DEBUG/INFO/WARNING/ERROR/CRITICAL)"
    )

    # Server Configuration
    host: str = Field(
        default="0.0.0.0",
        description="Server host"
    )
    port: int = Field(
        default=8000,
        description="Server port"
    )

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )

    @property
    def is_production(self) -> bool:
        """Check if running in production environment"""
        return self.environment.lower() == "production"

    @property
    def is_development(self) -> bool:
        """Check if running in development environment"""
        return self.environment.lower() == "development"


@lru_cache()
def get_settings() -> Settings:
    """
    Get cached settings instance (singleton pattern)

    Returns:
        Settings: Application settings
    """
    return Settings()
