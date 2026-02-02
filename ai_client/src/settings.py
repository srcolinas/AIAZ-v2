"""AI Client settings and configuration."""

from typing import Literal

import pydantic_settings


class Settings(pydantic_settings.BaseSettings):
    """Settings for the AI client."""

    # Server connection
    server_url: str = "http://localhost:8000"
    ws_url: str = "ws://localhost:8000"

    # AI Model configuration
    model_provider: Literal["openai", "anthropic"] = "openai"
    model_name: str = "gpt-4"

    # API keys (loaded from environment)
    openai_api_key: str = ""
    anthropic_api_key: str = ""

    # Game configuration
    player_name: str = "AI Player"
    game_id: str | None = None  # If None, will join first available game

    # AI behavior
    think_time_ms: int = 1000  # Simulated thinking time
    aggressive_mode: bool = False  # More aggressive trading/blocking

    model_config = pydantic_settings.SettingsConfigDict(
        env_file=".env", env_prefix="TEYUNA_AI_"
    )
