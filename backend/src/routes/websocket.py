"""WebSocket routes for real-time game communication."""

from __future__ import annotations

import asyncio
import json
import logging
import uuid
from enum import Enum
from typing import Any

import fastapi
import pydantic
from fastapi import WebSocket, WebSocketDisconnect

from src import auth, domain
from src.adapters import InMemoryGameStore
from src.dependencies import get_game_store

logger = logging.getLogger(__name__)

router = fastapi.APIRouter(tags=["websocket"])


class MessageType(str, Enum):
    """WebSocket message types."""

    # Client -> Server messages
    ROLL_DICE = "roll_dice"
    BUILD = "build"
    TRADE_BANK = "trade_bank"
    TRADE_PLAYER = "trade_player"
    ACCEPT_TRADE = "accept_trade"
    DECLINE_TRADE = "decline_trade"
    MOVE_CONQUISTADOR = "move_conquistador"
    DISCARD_RESOURCES = "discard_resources"
    END_TURN = "end_turn"
    BUY_CARD = "buy_card"
    PLAY_WARRIOR = "play_warrior"

    # Server -> Client messages
    GAME_STATE = "game_state"
    DICE_ROLLED = "dice_rolled"
    RESOURCES_COLLECTED = "resources_collected"
    BUILDING_PLACED = "building_placed"
    TRADE_PROPOSED = "trade_proposed"
    TRADE_COMPLETED = "trade_completed"
    TRADE_DECLINED = "trade_declined"
    CONQUISTADOR_MOVED = "conquistador_moved"
    TURN_CHANGED = "turn_changed"
    GAME_ENDED = "game_ended"
    ERROR = "error"
    PLAYER_JOINED = "player_joined"
    PLAYER_LEFT = "player_left"
    VIEWER_COUNT_CHANGED = "viewer_count_changed"
    DISCARD_REQUIRED = "discard_required"


class WebSocketMessage(pydantic.BaseModel):
    """Base WebSocket message structure."""

    type: str
    data: dict[str, Any] = pydantic.Field(default_factory=dict)


class ConnectionManager:
    """Manages WebSocket connections for all games."""

    def __init__(self) -> None:
        # game_id -> list of (websocket, player_id or None for viewers)
        self._connections: dict[
            uuid.UUID, list[tuple[WebSocket, uuid.UUID | None]]
        ] = {}
        self._lock = asyncio.Lock()

    async def connect(
        self,
        websocket: WebSocket,
        game_id: uuid.UUID,
        player_id: uuid.UUID | None = None,
    ) -> None:
        """Register a new WebSocket connection.

        Args:
            websocket: The WebSocket connection.
            game_id: The game to connect to.
            player_id: The player ID, or None for viewers.
        """
        await websocket.accept()
        async with self._lock:
            if game_id not in self._connections:
                self._connections[game_id] = []
            self._connections[game_id].append((websocket, player_id))

    async def disconnect(
        self,
        websocket: WebSocket,
        game_id: uuid.UUID,
    ) -> None:
        """Remove a WebSocket connection.

        Args:
            websocket: The WebSocket connection to remove.
            game_id: The game the connection was for.
        """
        async with self._lock:
            if game_id in self._connections:
                self._connections[game_id] = [
                    (ws, pid)
                    for ws, pid in self._connections[game_id]
                    if ws != websocket
                ]
                if not self._connections[game_id]:
                    del self._connections[game_id]

    async def broadcast(
        self,
        game_id: uuid.UUID,
        message: WebSocketMessage,
        exclude_player: uuid.UUID | None = None,
    ) -> None:
        """Broadcast a message to all connections for a game.

        Args:
            game_id: The game to broadcast to.
            message: The message to send.
            exclude_player: Optional player to exclude from broadcast.
        """
        async with self._lock:
            connections = self._connections.get(game_id, [])

        message_json = message.model_dump_json()
        for websocket, player_id in connections:
            if exclude_player is not None and player_id == exclude_player:
                continue
            try:
                await websocket.send_text(message_json)
            except Exception as e:
                logger.warning(f"Failed to send message to client: {e}")

    async def send_to_player(
        self,
        game_id: uuid.UUID,
        player_id: uuid.UUID,
        message: WebSocketMessage,
    ) -> None:
        """Send a message to a specific player.

        Args:
            game_id: The game the player is in.
            player_id: The player to send to.
            message: The message to send.
        """
        async with self._lock:
            connections = self._connections.get(game_id, [])

        message_json = message.model_dump_json()
        for websocket, pid in connections:
            if pid == player_id:
                try:
                    await websocket.send_text(message_json)
                except Exception as e:
                    logger.warning(f"Failed to send message to player {player_id}: {e}")

    def get_viewer_count(self, game_id: uuid.UUID) -> int:
        """Get the number of viewer connections (non-player connections)."""
        connections = self._connections.get(game_id, [])
        return sum(1 for _, pid in connections if pid is None)


# Global connection manager
connection_manager = ConnectionManager()


def game_state_to_message(game: domain.Game) -> WebSocketMessage:
    """Convert game state to a WebSocket message."""
    hexes = [
        {
            "q": h.coordinate.q,
            "r": h.coordinate.r,
            "hex_type": h.hex_type.value,
            "number_token": h.number_token,
        }
        for h in game.hexes
    ]

    players = [
        {
            "id": str(p.id),
            "username": p.username,
            "color": p.color,
            "victory_points": p.victory_points(
                game.buildings,
                game.longest_path_player_id == p.id,
                game.largest_army_player_id == p.id,
            ),
            "resource_count": p.resources.total(),
            "card_count": len(p.development_cards),
        }
        for p in game.players
    ]

    buildings = [
        {
            "type": b.building_type.value,
            "player_id": str(b.player_id),
            "location": {
                "hex_q": b.location.hex_coord.q,
                "hex_r": b.location.hex_coord.r,
                "direction": b.location.direction,
                "is_vertex": isinstance(b.location, domain.VertexCoordinate),
            },
        }
        for b in game.buildings
    ]

    return WebSocketMessage(
        type=MessageType.GAME_STATE,
        data={
            "id": str(game.id),
            "phase": game.phase.value,
            "hexes": hexes,
            "players": players,
            "buildings": buildings,
            "desert_location": (
                {"q": game.desert_coordinate.q, "r": game.desert_coordinate.r}
                if game.desert_coordinate
                else None
            ),
            "conquistador_location": (
                {
                    "q": game.conquistador_coordinate.q,
                    "r": game.conquistador_coordinate.r,
                }
                if game.conquistador_coordinate
                else None
            ),
            "current_player_id": (
                str(game.current_player.id) if game.current_player else None
            ),
            "longest_path_player_id": (
                str(game.longest_path_player_id)
                if game.longest_path_player_id
                else None
            ),
            "largest_army_player_id": (
                str(game.largest_army_player_id)
                if game.largest_army_player_id
                else None
            ),
            "winner_id": str(game.winner_id) if game.winner_id else None,
            "viewers_count": game.viewers_count,
            "last_dice_roll": game.last_dice_roll,
        },
    )


def player_resources_to_message(
    player: domain.Player, game: domain.Game
) -> WebSocketMessage:
    """Create a private message with player's resources."""
    return WebSocketMessage(
        type="player_resources",
        data={
            "resources": {
                "gold": player.resources.gold,
                "stone": player.resources.stone,
                "cotton": player.resources.cotton,
                "maize": player.resources.maize,
                "wood": player.resources.wood,
            },
            "development_cards": [
                {"type": c.card_type.value, "played": c.played}
                for c in player.development_cards
            ],
        },
    )


async def handle_roll_dice(
    game: domain.Game,
    player_id: uuid.UUID,
    _data: dict[str, Any],
    store: InMemoryGameStore,
) -> domain.Game:
    """Handle a dice roll action."""
    updated_game, die1, die2 = domain.roll_dice(game, player_id)
    await store.save(updated_game)

    # Broadcast dice result
    await connection_manager.broadcast(
        game.id,
        WebSocketMessage(
            type=MessageType.DICE_ROLLED,
            data={
                "player_id": str(player_id),
                "die1": die1,
                "die2": die2,
                "total": die1 + die2,
            },
        ),
    )

    # If 7 was rolled, notify players who need to discard
    if die1 + die2 == 7:
        discards = domain.handle_seven_roll_discards(updated_game)
        for pid, count in discards.items():
            await connection_manager.send_to_player(
                game.id,
                pid,
                WebSocketMessage(
                    type=MessageType.DISCARD_REQUIRED,
                    data={"count": count},
                ),
            )

    return updated_game


async def handle_build(
    game: domain.Game,
    player_id: uuid.UUID,
    data: dict[str, Any],
    store: InMemoryGameStore,
) -> domain.Game:
    """Handle a build action."""
    building_type = domain.BuildingType(data["building_type"])
    location_data = data["location"]

    if location_data.get("is_vertex", True):
        location: domain.VertexCoordinate | domain.EdgeCoordinate = (
            domain.VertexCoordinate(
                hex_coord=domain.HexCoordinate(
                    q=location_data["hex_q"],
                    r=location_data["hex_r"],
                ),
                direction=location_data["direction"],
            )
        )
    else:
        location = domain.EdgeCoordinate(
            hex_coord=domain.HexCoordinate(
                q=location_data["hex_q"],
                r=location_data["hex_r"],
            ),
            direction=location_data["direction"],
        )

    updated_game = domain.build(game, player_id, building_type, location)
    await store.save(updated_game)

    # Broadcast building placement
    await connection_manager.broadcast(
        game.id,
        WebSocketMessage(
            type=MessageType.BUILDING_PLACED,
            data={
                "player_id": str(player_id),
                "building_type": building_type.value,
                "location": location_data,
            },
        ),
    )

    # Check if game ended
    if updated_game.phase == domain.GamePhase.ENDED:
        await connection_manager.broadcast(
            game.id,
            WebSocketMessage(
                type=MessageType.GAME_ENDED,
                data={"winner_id": str(updated_game.winner_id)},
            ),
        )

    return updated_game


async def handle_trade_bank(
    game: domain.Game,
    player_id: uuid.UUID,
    data: dict[str, Any],
    store: InMemoryGameStore,
) -> domain.Game:
    """Handle a bank trade action."""
    give = domain.ResourceType(data["give"])
    receive = domain.ResourceType(data["receive"])

    updated_game = domain.trade_with_bank(game, player_id, give, receive)
    await store.save(updated_game)

    await connection_manager.broadcast(
        game.id,
        WebSocketMessage(
            type=MessageType.TRADE_COMPLETED,
            data={
                "player_id": str(player_id),
                "with_bank": True,
                "gave": give.value,
                "received": receive.value,
            },
        ),
    )

    return updated_game


async def handle_trade_player(
    game: domain.Game,
    player_id: uuid.UUID,
    data: dict[str, Any],
    store: InMemoryGameStore,
) -> domain.Game:
    """Handle a player trade proposal."""
    to_player_id = uuid.UUID(data["to_player_id"])

    offering = domain.Resources(
        gold=data.get("offering", {}).get("gold", 0),
        stone=data.get("offering", {}).get("stone", 0),
        cotton=data.get("offering", {}).get("cotton", 0),
        maize=data.get("offering", {}).get("maize", 0),
        wood=data.get("offering", {}).get("wood", 0),
    )

    requesting = domain.Resources(
        gold=data.get("requesting", {}).get("gold", 0),
        stone=data.get("requesting", {}).get("stone", 0),
        cotton=data.get("requesting", {}).get("cotton", 0),
        maize=data.get("requesting", {}).get("maize", 0),
        wood=data.get("requesting", {}).get("wood", 0),
    )

    updated_game = domain.propose_trade(
        game, player_id, to_player_id, offering, requesting
    )
    await store.save(updated_game)

    await connection_manager.broadcast(
        game.id,
        WebSocketMessage(
            type=MessageType.TRADE_PROPOSED,
            data={
                "from_player_id": str(player_id),
                "to_player_id": str(to_player_id),
                "offering": {
                    "gold": offering.gold,
                    "stone": offering.stone,
                    "cotton": offering.cotton,
                    "maize": offering.maize,
                    "wood": offering.wood,
                },
                "requesting": {
                    "gold": requesting.gold,
                    "stone": requesting.stone,
                    "cotton": requesting.cotton,
                    "maize": requesting.maize,
                    "wood": requesting.wood,
                },
            },
        ),
    )

    return updated_game


async def handle_accept_trade(
    game: domain.Game,
    player_id: uuid.UUID,
    _data: dict[str, Any],
    store: InMemoryGameStore,
) -> domain.Game:
    """Handle accepting a trade."""
    updated_game = domain.accept_trade(game, player_id)
    await store.save(updated_game)

    await connection_manager.broadcast(
        game.id,
        WebSocketMessage(
            type=MessageType.TRADE_COMPLETED,
            data={
                "accepted_by": str(player_id),
                "with_bank": False,
            },
        ),
    )

    return updated_game


async def handle_decline_trade(
    game: domain.Game,
    player_id: uuid.UUID,
    _data: dict[str, Any],
    store: InMemoryGameStore,
) -> domain.Game:
    """Handle declining a trade."""
    updated_game = domain.decline_trade(game, player_id)
    await store.save(updated_game)

    await connection_manager.broadcast(
        game.id,
        WebSocketMessage(
            type=MessageType.TRADE_DECLINED,
            data={"declined_by": str(player_id)},
        ),
    )

    return updated_game


async def handle_move_conquistador(
    game: domain.Game,
    player_id: uuid.UUID,
    data: dict[str, Any],
    store: InMemoryGameStore,
) -> domain.Game:
    """Handle moving the conquistador."""
    new_location = domain.HexCoordinate(
        q=data["location"]["q"],
        r=data["location"]["r"],
    )
    steal_from = uuid.UUID(data["steal_from"]) if data.get("steal_from") else None

    updated_game = domain.move_conquistador(game, player_id, new_location, steal_from)
    await store.save(updated_game)

    await connection_manager.broadcast(
        game.id,
        WebSocketMessage(
            type=MessageType.CONQUISTADOR_MOVED,
            data={
                "player_id": str(player_id),
                "location": {"q": new_location.q, "r": new_location.r},
                "stole_from": str(steal_from) if steal_from else None,
            },
        ),
    )

    return updated_game


async def handle_discard_resources(
    game: domain.Game,
    player_id: uuid.UUID,
    data: dict[str, Any],
    store: InMemoryGameStore,
) -> domain.Game:
    """Handle discarding resources (when 7 is rolled)."""
    to_discard = domain.Resources(
        gold=data.get("gold", 0),
        stone=data.get("stone", 0),
        cotton=data.get("cotton", 0),
        maize=data.get("maize", 0),
        wood=data.get("wood", 0),
    )

    updated_game = domain.discard_resources(game, player_id, to_discard)
    await store.save(updated_game)

    return updated_game


async def handle_end_turn(
    game: domain.Game,
    player_id: uuid.UUID,
    _data: dict[str, Any],
    store: InMemoryGameStore,
) -> domain.Game:
    """Handle ending a turn."""
    updated_game = domain.end_turn(game, player_id)
    await store.save(updated_game)

    await connection_manager.broadcast(
        game.id,
        WebSocketMessage(
            type=MessageType.TURN_CHANGED,
            data={
                "previous_player_id": str(player_id),
                "current_player_id": (
                    str(updated_game.current_player.id)
                    if updated_game.current_player
                    else None
                ),
                "phase": updated_game.phase.value,
            },
        ),
    )

    return updated_game


async def handle_buy_card(
    game: domain.Game,
    player_id: uuid.UUID,
    _data: dict[str, Any],
    store: InMemoryGameStore,
) -> domain.Game:
    """Handle buying a development card."""
    updated_game, card_type = domain.buy_development_card(game, player_id)
    await store.save(updated_game)

    # Only tell the player what card they got (private info)
    await connection_manager.send_to_player(
        game.id,
        player_id,
        WebSocketMessage(
            type="card_purchased",
            data={"card_type": card_type.value},
        ),
    )

    # Broadcast that a card was purchased (public info)
    await connection_manager.broadcast(
        game.id,
        WebSocketMessage(
            type="card_purchased_public",
            data={"player_id": str(player_id)},
        ),
        exclude_player=player_id,
    )

    return updated_game


async def handle_play_warrior(
    game: domain.Game,
    player_id: uuid.UUID,
    data: dict[str, Any],
    store: InMemoryGameStore,
) -> domain.Game:
    """Handle playing a warrior card."""
    new_location = domain.HexCoordinate(
        q=data["location"]["q"],
        r=data["location"]["r"],
    )
    steal_from = uuid.UUID(data["steal_from"]) if data.get("steal_from") else None

    updated_game = domain.play_warrior_card(game, player_id, new_location, steal_from)
    await store.save(updated_game)

    await connection_manager.broadcast(
        game.id,
        WebSocketMessage(
            type=MessageType.CONQUISTADOR_MOVED,
            data={
                "player_id": str(player_id),
                "location": {"q": new_location.q, "r": new_location.r},
                "stole_from": str(steal_from) if steal_from else None,
                "via_warrior_card": True,
            },
        ),
    )

    return updated_game


# Message handlers mapping
MESSAGE_HANDLERS = {
    MessageType.ROLL_DICE: handle_roll_dice,
    MessageType.BUILD: handle_build,
    MessageType.TRADE_BANK: handle_trade_bank,
    MessageType.TRADE_PLAYER: handle_trade_player,
    MessageType.ACCEPT_TRADE: handle_accept_trade,
    MessageType.DECLINE_TRADE: handle_decline_trade,
    MessageType.MOVE_CONQUISTADOR: handle_move_conquistador,
    MessageType.DISCARD_RESOURCES: handle_discard_resources,
    MessageType.END_TURN: handle_end_turn,
    MessageType.BUY_CARD: handle_buy_card,
    MessageType.PLAY_WARRIOR: handle_play_warrior,
}


@router.websocket("/games/{game_id}/ws")
async def game_websocket(
    websocket: WebSocket,
    game_id: uuid.UUID,
    token: str | None = None,
) -> None:
    """WebSocket endpoint for real-time game updates.

    Connect with a token query parameter for authenticated player access,
    or without for viewer access.

    Args:
        websocket: The WebSocket connection.
        game_id: The game to connect to.
        token: Optional JWT token for player authentication.
    """
    store = get_game_store()

    # Verify game exists
    game = await store.get(game_id)
    if game is None:
        await websocket.close(code=4004, reason="Game not found")
        return

    # Authenticate if token provided
    player_id: uuid.UUID | None = None
    if token:
        try:
            token_data = auth.decode_token(token)
            if token_data.game_id != game_id:
                await websocket.close(code=4003, reason="Invalid token for this game")
                return
            player_id = token_data.player_id
        except Exception as e:
            logger.warning(f"WebSocket auth failed: {e}")
            await websocket.close(code=4001, reason="Invalid token")
            return

    # Connect
    await connection_manager.connect(websocket, game_id, player_id)

    # Update viewer count if this is a viewer
    if player_id is None:
        game = await store.get(game_id)
        if game:
            updated_game = domain.increment_viewers(game)
            await store.save(updated_game)
            await connection_manager.broadcast(
                game_id,
                WebSocketMessage(
                    type=MessageType.VIEWER_COUNT_CHANGED,
                    data={"count": updated_game.viewers_count},
                ),
            )

    try:
        # Send initial game state
        game = await store.get(game_id)
        if game:
            await websocket.send_text(game_state_to_message(game).model_dump_json())

            # If player, also send their private info
            if player_id:
                player = game.get_player_by_id(player_id)
                if player:
                    await websocket.send_text(
                        player_resources_to_message(player, game).model_dump_json()
                    )

        # Message loop
        while True:
            data = await websocket.receive_text()

            # Only authenticated players can send actions
            if player_id is None:
                continue

            try:
                message = json.loads(data)
                msg_type = message.get("type")
                msg_data = message.get("data", {})

                handler = MESSAGE_HANDLERS.get(msg_type)
                if handler:
                    game = await store.get(game_id)
                    if game:
                        try:
                            updated_game = await handler(
                                game, player_id, msg_data, store
                            )
                            # Send updated game state to all
                            await connection_manager.broadcast(
                                game_id,
                                game_state_to_message(updated_game),
                            )
                            # Send private resources to each player
                            for p in updated_game.players:
                                await connection_manager.send_to_player(
                                    game_id,
                                    p.id,
                                    player_resources_to_message(p, updated_game),
                                )
                        except (
                            domain.GameError,
                            domain.InvalidActionError,
                            domain.NotPlayerTurnError,
                            domain.InsufficientResourcesError,
                        ) as e:
                            await websocket.send_text(
                                WebSocketMessage(
                                    type=MessageType.ERROR,
                                    data={"message": str(e)},
                                ).model_dump_json()
                            )
                else:
                    await websocket.send_text(
                        WebSocketMessage(
                            type=MessageType.ERROR,
                            data={"message": f"Unknown message type: {msg_type}"},
                        ).model_dump_json()
                    )

            except json.JSONDecodeError:
                await websocket.send_text(
                    WebSocketMessage(
                        type=MessageType.ERROR,
                        data={"message": "Invalid JSON"},
                    ).model_dump_json()
                )

    except WebSocketDisconnect:
        pass
    finally:
        await connection_manager.disconnect(websocket, game_id)

        # Update viewer count if this was a viewer
        if player_id is None:
            game = await store.get(game_id)
            if game:
                updated_game = domain.decrement_viewers(game)
                await store.save(updated_game)
                await connection_manager.broadcast(
                    game_id,
                    WebSocketMessage(
                        type=MessageType.VIEWER_COUNT_CHANGED,
                        data={"count": updated_game.viewers_count},
                    ),
                )
