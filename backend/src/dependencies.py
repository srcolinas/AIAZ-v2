import functools
from typing import Annotated

import fastapi

from . import settings as settings_
from .adapters import InMemoryGameStore


@functools.cache
def settings() -> settings_.Settings:
    """Get application settings (cached)."""
    return settings_.Settings()


# Global game store instance (singleton for the application)
_game_store: InMemoryGameStore | None = None


def get_game_store() -> InMemoryGameStore:
    """Get the game store instance.

    Returns:
        The shared game store instance.
    """
    global _game_store
    if _game_store is None:
        _game_store = InMemoryGameStore()
    return _game_store


def reset_game_store() -> None:
    """Reset the game store (for testing)."""
    global _game_store
    _game_store = None


# Type alias for dependency injection
GameStoreDep = Annotated[InMemoryGameStore, fastapi.Depends(get_game_store)]
