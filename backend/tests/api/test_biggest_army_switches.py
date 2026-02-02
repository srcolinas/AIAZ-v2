"""Tests for largest army bonus tracking."""

import fastapi.testclient as testclient

from src.domain import (
    Game,
    GamePhase,
    create_game,
    join_game,
    start_game,
    update_largest_army,
    MINIMUM_ARMY_SIZE,
)


def create_game_in_development() -> Game:
    """Create a game in development phase."""
    game = create_game(3, seed=42)

    game, player1 = join_game(game, "Player1")
    game, player2 = join_game(game, "Player2")
    game, player3 = join_game(game, "Player3")

    game = start_game(game)

    game = game.model_copy(
        update={
            "phase": GamePhase.DEVELOPMENT,
            "current_player_index": 0,
        }
    )

    return game


def test_no_largest_army_with_fewer_than_minimum_warriors(
    client: testclient.TestClient,
) -> None:
    """Test that no one has largest army with < minimum warriors."""
    game = create_game_in_development()

    # All players have 0 warriors
    assert game.largest_army_player_id is None

    updated_game = update_largest_army(game)
    assert updated_game.largest_army_player_id is None


def test_player_gets_largest_army_at_minimum_threshold(
    client: testclient.TestClient,
) -> None:
    """Test that player gets largest army when reaching minimum threshold."""
    game = create_game_in_development()
    player = game.players[0]

    # Give player minimum warriors
    updated_player = player.model_copy(update={"warriors_played": MINIMUM_ARMY_SIZE})
    updated_players = [updated_player if p.id == player.id else p for p in game.players]
    game = game.model_copy(update={"players": updated_players})

    updated_game = update_largest_army(game)

    assert updated_game.largest_army_player_id == player.id


def test_largest_army_switches_when_another_player_surpasses(
    client: testclient.TestClient,
) -> None:
    """Test that largest army switches when another player plays more warriors."""
    game = create_game_in_development()
    player1 = game.players[0]
    player2 = game.players[1]

    # Player 1 has minimum warriors
    updated_p1 = player1.model_copy(update={"warriors_played": MINIMUM_ARMY_SIZE})
    updated_players = [updated_p1 if p.id == player1.id else p for p in game.players]
    game = game.model_copy(update={"players": updated_players})
    game = update_largest_army(game)

    assert game.largest_army_player_id == player1.id

    # Player 2 plays more warriors
    updated_p2 = player2.model_copy(update={"warriors_played": MINIMUM_ARMY_SIZE + 1})
    updated_players = [
        updated_p2 if p.id == player2.id else updated_p1 if p.id == player1.id else p
        for p in game.players
    ]
    game = game.model_copy(update={"players": updated_players})
    game = update_largest_army(game)

    # Largest army should switch to player 2
    assert game.largest_army_player_id == player2.id


def test_largest_army_does_not_switch_on_tie(
    client: testclient.TestClient,
) -> None:
    """Test that largest army doesn't switch when another player ties."""
    game = create_game_in_development()
    player1 = game.players[0]
    player2 = game.players[1]

    # Player 1 has minimum warriors first
    updated_p1 = player1.model_copy(update={"warriors_played": MINIMUM_ARMY_SIZE})
    updated_players = [updated_p1 if p.id == player1.id else p for p in game.players]
    game = game.model_copy(
        update={
            "players": updated_players,
            "largest_army_player_id": player1.id,
        }
    )

    # Player 2 ties
    updated_p2 = player2.model_copy(update={"warriors_played": MINIMUM_ARMY_SIZE})
    updated_players = [
        updated_p2 if p.id == player2.id else updated_p1 if p.id == player1.id else p
        for p in game.players
    ]
    game = game.model_copy(update={"players": updated_players})
    game = update_largest_army(game)

    # Largest army should stay with player 1 (first to achieve it)
    # The update function only changes when someone strictly beats the current holder
    assert game.largest_army_player_id == player1.id
