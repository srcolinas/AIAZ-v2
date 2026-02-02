from typing import Literal

import pydantic
import pydantic_settings


class Settings(pydantic_settings.BaseSettings):
    """Application settings loaded from environment variables."""

    # NOTE: use secrets for potentially sensible data
    environment: Literal["production", "development", "staging", "local"] = "local"

    loglevel: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"

    # JWT settings
    jwt_secret: str = pydantic.Field(
        default="development-secret-key-change-in-production",
        description="Secret key for JWT token signing",
    )
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60 * 24  # 24 hours

    model_config = pydantic_settings.SettingsConfigDict(
        env_file=".env", env_prefix="TEYUNA_"
    )
