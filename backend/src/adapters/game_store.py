"""Game storage adapters for Teyuna."""

from __future__ import annotations

import asyncio
import uuid
from abc import ABC, abstractmethod
from typing import Protocol, runtime_checkable

from src.domain import Game


@runtime_checkable
class GameStore(Protocol):
    """Protocol for game storage implementations."""

    async def save(self, game: Game) -> None:
        """Save a game to the store."""
        ...

    async def get(self, game_id: uuid.UUID) -> Game | None:
        """Get a game by ID."""
        ...

    async def delete(self, game_id: uuid.UUID) -> bool:
        """Delete a game. Returns True if game existed."""
        ...

    async def list_all(self) -> list[Game]:
        """List all games."""
        ...


class InMemoryGameStore:
    """In-memory game store implementation.

    Thread-safe using asyncio.Lock.
    """

    def __init__(self) -> None:
        self._games: dict[uuid.UUID, Game] = {}
        self._lock = asyncio.Lock()

    async def save(self, game: Game) -> None:
        """Save a game to the store.

        Args:
            game: The game to save. Will overwrite if game ID exists.
        """
        async with self._lock:
            self._games[game.id] = game

    async def get(self, game_id: uuid.UUID) -> Game | None:
        """Get a game by ID.

        Args:
            game_id: The UUID of the game to retrieve.

        Returns:
            The game if found, None otherwise.
        """
        async with self._lock:
            return self._games.get(game_id)

    async def delete(self, game_id: uuid.UUID) -> bool:
        """Delete a game from the store.

        Args:
            game_id: The UUID of the game to delete.

        Returns:
            True if the game existed and was deleted, False otherwise.
        """
        async with self._lock:
            if game_id in self._games:
                del self._games[game_id]
                return True
            return False

    async def list_all(self) -> list[Game]:
        """List all games in the store.

        Returns:
            List of all games.
        """
        async with self._lock:
            return list(self._games.values())

    async def clear(self) -> None:
        """Clear all games from the store."""
        async with self._lock:
            self._games.clear()

    async def count(self) -> int:
        """Get the number of games in the store."""
        async with self._lock:
            return len(self._games)


class BaseGameStore(ABC):
    """Abstract base class for game stores.

    Use this if you prefer inheritance over protocols.
    """

    @abstractmethod
    async def save(self, game: Game) -> None:
        """Save a game to the store."""
        pass

    @abstractmethod
    async def get(self, game_id: uuid.UUID) -> Game | None:
        """Get a game by ID."""
        pass

    @abstractmethod
    async def delete(self, game_id: uuid.UUID) -> bool:
        """Delete a game. Returns True if game existed."""
        pass

    @abstractmethod
    async def list_all(self) -> list[Game]:
        """List all games."""
        pass
