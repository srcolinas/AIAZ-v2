"""Game REST API routes."""

from __future__ import annotations

import uuid
from typing import Annotated

import fastapi
import pydantic
from fastapi import Depends, HTTPException, status

from src import auth, domain
from src.dependencies import GameStoreDep

router = fastapi.APIRouter(prefix="/games", tags=["games"])


# Request/Response models


class CreateGameRequest(pydantic.BaseModel):
    """Request body for creating a new game."""

    num_players: Annotated[int, pydantic.Field(ge=3, le=4)]


class JoinGameRequest(pydantic.BaseModel):
    """Request body for joining a game."""

    username: Annotated[str, pydantic.Field(min_length=1, max_length=50)]


class JoinGameResponse(pydantic.BaseModel):
    """Response for successful game join."""

    token: str
    player_id: uuid.UUID
    username: str


class HexResponse(pydantic.BaseModel):
    """Hex representation for API responses."""

    q: int
    r: int
    hex_type: str
    number_token: int | None


class PlayerResponse(pydantic.BaseModel):
    """Player representation for API responses (public info only)."""

    id: uuid.UUID
    username: str
    color: str
    victory_points: int


class GameResponse(pydantic.BaseModel):
    """Game state for API responses."""

    id: uuid.UUID
    max_players: int
    phase: str
    hexes: list[HexResponse]
    desert_location: dict[str, int] | None
    conquistador_location: dict[str, int] | None
    players: list[PlayerResponse]
    current_player_id: uuid.UUID | None
    longest_path_player_id: uuid.UUID | None
    largest_army_player_id: uuid.UUID | None
    winner_id: uuid.UUID | None
    viewers_count: int


def game_to_response(game: domain.Game) -> GameResponse:
    """Convert a Game domain model to an API response."""
    hexes = [
        HexResponse(
            q=h.coordinate.q,
            r=h.coordinate.r,
            hex_type=h.hex_type.value,
            number_token=h.number_token,
        )
        for h in game.hexes
    ]

    players = [
        PlayerResponse(
            id=p.id,
            username=p.username,
            color=p.color,
            victory_points=p.victory_points(
                game.buildings,
                game.longest_path_player_id == p.id,
                game.largest_army_player_id == p.id,
            ),
        )
        for p in game.players
    ]

    desert_loc = None
    if game.desert_coordinate:
        desert_loc = {"q": game.desert_coordinate.q, "r": game.desert_coordinate.r}

    conquistador_loc = None
    if game.conquistador_coordinate:
        conquistador_loc = {
            "q": game.conquistador_coordinate.q,
            "r": game.conquistador_coordinate.r,
        }

    current_player_id = None
    if game.current_player:
        current_player_id = game.current_player.id

    return GameResponse(
        id=game.id,
        max_players=game.max_players,
        phase=game.phase.value,
        hexes=hexes,
        desert_location=desert_loc,
        conquistador_location=conquistador_loc,
        players=players,
        current_player_id=current_player_id,
        longest_path_player_id=game.longest_path_player_id,
        largest_army_player_id=game.largest_army_player_id,
        winner_id=game.winner_id,
        viewers_count=game.viewers_count,
    )


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=GameResponse,
    summary="Create a new game",
)
async def create_game(
    request: CreateGameRequest,
    store: GameStoreDep,
) -> GameResponse:
    """Create a new Teyuna game.

    Args:
        request: Game configuration (number of players).
        store: Game storage dependency.

    Returns:
        The created game state.
    """
    try:
        game = domain.create_game(request.num_players)
        await store.save(game)
        return game_to_response(game)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        ) from e


@router.get(
    "/{game_id}",
    response_model=GameResponse,
    summary="Get game state",
)
async def get_game(
    game_id: uuid.UUID,
    store: GameStoreDep,
) -> GameResponse:
    """Get the current state of a game.

    Args:
        game_id: The game's UUID.
        store: Game storage dependency.

    Returns:
        The current game state.
    """
    game = await store.get(game_id)
    if game is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Game not found",
        )
    return game_to_response(game)


@router.post(
    "/{game_id}/join",
    response_model=JoinGameResponse,
    summary="Join a game",
)
async def join_game(
    game_id: uuid.UUID,
    request: JoinGameRequest,
    store: GameStoreDep,
) -> JoinGameResponse:
    """Join an existing game.

    Args:
        game_id: The game's UUID.
        request: Join request with username.
        store: Game storage dependency.

    Returns:
        JWT token for the player.
    """
    game = await store.get(game_id)
    if game is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Game not found",
        )

    try:
        updated_game, player = domain.join_game(game, request.username)
        await store.save(updated_game)

        # Create JWT token for the player
        token = auth.create_player_token(
            player_id=player.id,
            game_id=game_id,
            username=player.username,
        )

        return JoinGameResponse(
            token=token,
            player_id=player.id,
            username=player.username,
        )
    except domain.InvalidActionError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        ) from e
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        ) from e


@router.post(
    "/{game_id}/start",
    response_model=GameResponse,
    summary="Start the game",
)
async def start_game(
    game_id: uuid.UUID,
    store: GameStoreDep,
    token: Annotated[auth.TokenData, Depends(auth.get_required_token)],
) -> GameResponse:
    """Start a game that has all players joined.

    Args:
        game_id: The game's UUID.
        store: Game storage dependency.
        token: Player's authentication token.

    Returns:
        The updated game state.
    """
    # Verify token is for this game
    auth.verify_game_access(token, game_id)

    game = await store.get(game_id)
    if game is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Game not found",
        )

    try:
        updated_game = domain.start_game(game)
        await store.save(updated_game)
        return game_to_response(updated_game)
    except domain.InvalidActionError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        ) from e


@router.get(
    "",
    response_model=list[GameResponse],
    summary="List all games",
)
async def list_games(
    store: GameStoreDep,
) -> list[GameResponse]:
    """List all available games.

    Args:
        store: Game storage dependency.

    Returns:
        List of all games.
    """
    games = await store.list_all()
    return [game_to_response(g) for g in games]
