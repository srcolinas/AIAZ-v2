"""Adapters for external services and storage."""

from .game_store import BaseGameStore, GameStore, InMemoryGameStore

__all__ = [
    "BaseGameStore",
    "GameStore",
    "InMemoryGameStore",
]
