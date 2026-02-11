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

    # WhatsApp API Configuration (Old API - keeping for backwards compatibility)
    whatsapp_api_url: Optional[str] = Field(
        default=None,
        description="URL of the WhatsApp API service (deprecated - use Meta API)"
    )
    whatsapp_api_key: Optional[str] = Field(
        default=None,
        description="API key for WhatsApp service (deprecated - use Meta API)"
    )
    
    # Meta WhatsApp Cloud API Configuration
    meta_phone_number_id: Optional[str] = Field(
        default=None,
        description="Meta WhatsApp Business Phone Number ID"
    )
    meta_access_token: Optional[str] = Field(
        default=None,
        description="Meta Access Token for WhatsApp Cloud API"
    )
    meta_api_version: str = Field(
        default="v18.0",
        description="Meta Graph API version"
    )
    
    default_recipient: Optional[str] = Field(
        default=None,
        description="Default WhatsApp recipient number (without +, e.g., 1234567890)"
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
