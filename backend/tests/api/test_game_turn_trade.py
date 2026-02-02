"""Tests for trading in game turns."""

import pytest
import fastapi.testclient as testclient

from src.domain import (
    GamePhase,
    ResourceType,
    Resources,
    create_game,
    join_game,
    start_game,
    trade_with_bank,
    NotPlayerTurnError,
    InsufficientResourcesError,
)


def create_game_in_development_with_resources() -> tuple:
    """Create a game in development phase with players having resources."""
    game = create_game(3, seed=42)

    game, player1 = join_game(game, "Player1")
    game, player2 = join_game(game, "Player2")
    game, player3 = join_game(game, "Player3")

    game = start_game(game)

    # Force to development phase
    game = game.model_copy(
        update={
            "phase": GamePhase.DEVELOPMENT,
            "current_player_index": 0,
        }
    )

    # Give players some resources
    updated_players = []
    for i, player in enumerate(game.players):
        if i == 0:
            # First player gets 4 wood for trading
            new_resources = Resources(wood=4)
        else:
            new_resources = Resources()
        updated_players.append(player.model_copy(update={"resources": new_resources}))

    game = game.model_copy(update={"players": updated_players})

    return game, updated_players[0], updated_players[1]


def test_players_can_only_trade_with_player_in_turn(
    client: testclient.TestClient,
) -> None:
    """Test that only the active player can initiate trades."""
    game, current_player, other_player = create_game_in_development_with_resources()

    # Try to trade as non-active player
    with pytest.raises(NotPlayerTurnError):
        trade_with_bank(
            game,
            other_player.id,  # Not the current player
            ResourceType.WOOD,
            ResourceType.STONE,
        )


def test_player_in_turn_can_trade_with_bank(client: testclient.TestClient) -> None:
    """Test that the active player can trade with the bank."""
    game, current_player, _ = create_game_in_development_with_resources()

    # Verify current player has 4 wood
    assert current_player.resources.wood == 4

    # Trade 4 wood for 1 stone
    updated_game = trade_with_bank(
        game,
        current_player.id,
        ResourceType.WOOD,
        ResourceType.STONE,
    )

    # Verify trade completed
    updated_player = updated_game.get_player_by_id(current_player.id)
    assert updated_player is not None
    assert updated_player.resources.wood == 0
    assert updated_player.resources.stone == 1


def test_bank_trade_requires_4_resources(client: testclient.TestClient) -> None:
    """Test that bank trade requires 4 of the same resource."""
    game, current_player, _ = create_game_in_development_with_resources()

    # Give player only 3 wood
    updated_player = current_player.model_copy(update={"resources": Resources(wood=3)})
    updated_players = [
        updated_player if p.id == current_player.id else p for p in game.players
    ]
    game = game.model_copy(update={"players": updated_players})

    # Try to trade with insufficient resources
    with pytest.raises(InsufficientResourcesError):
        trade_with_bank(
            game,
            current_player.id,
            ResourceType.WOOD,
            ResourceType.STONE,
        )
