"""HTTP and WebSocket client for the Teyuna game server."""

from __future__ import annotations

import asyncio
import json
import logging
from typing import Any, Callable

import httpx
import websockets
from websockets.asyncio.client import ClientConnection

from .models import GameState, PlayerResources
from .settings import Settings

logger = logging.getLogger(__name__)


class GameClient:
    """Client for interacting with the Teyuna game server."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.http_client = httpx.AsyncClient(base_url=settings.server_url)
        self.ws: ClientConnection | None = None
        self.token: str | None = None
        self.player_id: str | None = None
        self.game_id: str | None = None
        self._message_handlers: list[Callable[[dict[str, Any]], None]] = []

    async def close(self) -> None:
        """Close all connections."""
        if self.ws:
            await self.ws.close()
        await self.http_client.aclose()

    def add_message_handler(
        self, handler: Callable[[dict[str, Any]], None]
    ) -> None:
        """Add a handler for WebSocket messages."""
        self._message_handlers.append(handler)

    # HTTP API methods

    async def list_games(self) -> list[dict[str, Any]]:
        """List all available games."""
        response = await self.http_client.get("/games")
        response.raise_for_status()
        return response.json()

    async def create_game(self, num_players: int = 3) -> dict[str, Any]:
        """Create a new game."""
        response = await self.http_client.post(
            "/games", json={"num_players": num_players}
        )
        response.raise_for_status()
        return response.json()

    async def join_game(self, game_id: str, username: str) -> dict[str, Any]:
        """Join an existing game."""
        response = await self.http_client.post(
            f"/games/{game_id}/join", json={"username": username}
        )
        response.raise_for_status()
        data = response.json()

        self.token = data["token"]
        self.player_id = data["player_id"]
        self.game_id = game_id

        return data

    async def start_game(self, game_id: str) -> dict[str, Any]:
        """Start a game."""
        if not self.token:
            raise RuntimeError("Must join game before starting")

        response = await self.http_client.post(
            f"/games/{game_id}/start",
            headers={"Authorization": f"Bearer {self.token}"},
        )
        response.raise_for_status()
        return response.json()

    async def get_game(self, game_id: str) -> dict[str, Any]:
        """Get current game state."""
        response = await self.http_client.get(f"/games/{game_id}")
        response.raise_for_status()
        return response.json()

    # WebSocket methods

    async def connect_websocket(self) -> None:
        """Connect to the game WebSocket."""
        if not self.game_id or not self.token:
            raise RuntimeError("Must join game before connecting")

        ws_url = f"{self.settings.ws_url}/games/{self.game_id}/ws?token={self.token}"
        self.ws = await websockets.connect(ws_url)
        logger.info(f"Connected to WebSocket for game {self.game_id}")

    async def receive_messages(
        self,
        on_game_state: Callable[[GameState], None] | None = None,
        on_player_resources: Callable[[PlayerResources], None] | None = None,
        on_error: Callable[[str], None] | None = None,
    ) -> None:
        """Receive and process WebSocket messages."""
        if not self.ws:
            raise RuntimeError("WebSocket not connected")

        try:
            async for message in self.ws:
                try:
                    data = json.loads(message)
                    msg_type = data.get("type")
                    msg_data = data.get("data", {})

                    # Call registered handlers
                    for handler in self._message_handlers:
                        handler(data)

                    # Call specific handlers
                    if msg_type == "game_state" and on_game_state:
                        game_state = GameState.model_validate(msg_data)
                        on_game_state(game_state)
                    elif msg_type == "player_resources" and on_player_resources:
                        resources = PlayerResources.model_validate(msg_data)
                        on_player_resources(resources)
                    elif msg_type == "error" and on_error:
                        on_error(msg_data.get("message", "Unknown error"))

                except json.JSONDecodeError:
                    logger.warning("Received invalid JSON message")
                except Exception as e:
                    logger.error(f"Error processing message: {e}")

        except websockets.ConnectionClosed:
            logger.info("WebSocket connection closed")

    async def send_action(self, action_type: str, data: dict[str, Any] | None = None) -> None:
        """Send an action to the server."""
        if not self.ws:
            raise RuntimeError("WebSocket not connected")

        message = {"type": action_type, "data": data or {}}
        await self.ws.send(json.dumps(message))

    # Game action methods

    async def roll_dice(self) -> None:
        """Roll the dice."""
        await self.send_action("roll_dice")

    async def end_turn(self) -> None:
        """End the current turn."""
        await self.send_action("end_turn")

    async def build(
        self,
        building_type: str,
        hex_q: int,
        hex_r: int,
        direction: int,
        is_vertex: bool = True,
    ) -> None:
        """Build a structure."""
        await self.send_action(
            "build",
            {
                "building_type": building_type,
                "location": {
                    "hex_q": hex_q,
                    "hex_r": hex_r,
                    "direction": direction,
                    "is_vertex": is_vertex,
                },
            },
        )

    async def trade_bank(self, give: str, receive: str) -> None:
        """Trade with the bank (4:1 ratio)."""
        await self.send_action("trade_bank", {"give": give, "receive": receive})

    async def move_conquistador(
        self, q: int, r: int, steal_from: str | None = None
    ) -> None:
        """Move the conquistador."""
        await self.send_action(
            "move_conquistador",
            {"location": {"q": q, "r": r}, "steal_from": steal_from},
        )

    async def buy_card(self) -> None:
        """Buy a development card."""
        await self.send_action("buy_card")

    async def play_warrior(
        self, q: int, r: int, steal_from: str | None = None
    ) -> None:
        """Play a warrior card."""
        await self.send_action(
            "play_warrior",
            {"location": {"q": q, "r": r}, "steal_from": steal_from},
        )

    async def discard_resources(
        self,
        gold: int = 0,
        stone: int = 0,
        cotton: int = 0,
        maize: int = 0,
        wood: int = 0,
    ) -> None:
        """Discard resources (when 7 is rolled)."""
        await self.send_action(
            "discard_resources",
            {
                "gold": gold,
                "stone": stone,
                "cotton": cotton,
                "maize": maize,
                "wood": wood,
            },
        )
