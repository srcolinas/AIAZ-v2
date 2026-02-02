"""API routes for Teyuna game server."""

from .game import router as game_router
from .websocket import router as websocket_router

__all__ = ["game_router", "websocket_router"]
