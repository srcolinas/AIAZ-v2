"""Tests for conquistador mechanics."""

import pytest
import fastapi.testclient as testclient

from src.domain import (
    GamePhase,
    Resources,
    create_game,
    discard_resources,
    handle_seven_roll_discards,
    join_game,
    move_conquistador,
    start_game,
    InvalidActionError,
)


def create_game_in_development_after_seven() -> tuple:
    """Create a game in development phase after a 7 was rolled."""
    game = create_game(3, seed=42)

    game, player1 = join_game(game, "Player1")
    game, player2 = join_game(game, "Player2")
    game, player3 = join_game(game, "Player3")

    game = start_game(game)

    # Force to development phase with dice roll of 7
    game = game.model_copy(
        update={
            "phase": GamePhase.DEVELOPMENT,
            "current_player_index": 0,
            "last_dice_roll": (3, 4),  # Total = 7
        }
    )

    return game, game.players[0], game.players[1]


def test_conquistator_can_be_moved_by_active_player(
    client: testclient.TestClient,
) -> None:
    """Test that active player can move conquistador after rolling 7."""
    game, current_player, _ = create_game_in_development_after_seven()

    # Get a valid target hex (not the current conquistador location)
    current_location = game.conquistador_coordinate
    target_hex = next(h for h in game.hexes if h.coordinate != current_location)

    updated_game = move_conquistador(
        game,
        current_player.id,
        target_hex.coordinate,
        None,  # No stealing
    )

    # Verify conquistador moved
    assert updated_game.conquistador_coordinate == target_hex.coordinate


def test_active_player_can_take_resource_from_selected_player_with_conquistator(
    client: testclient.TestClient,
) -> None:
    """Test that active player can steal a resource when moving conquistador."""
    game, current_player, target_player = create_game_in_development_after_seven()

    # Give target player some resources
    target_with_resources = target_player.model_copy(
        update={"resources": Resources(gold=2, stone=1)}
    )
    updated_players = [
        target_with_resources if p.id == target_player.id else p for p in game.players
    ]
    game = game.model_copy(update={"players": updated_players})

    # Get a valid target hex
    current_location = game.conquistador_coordinate
    target_hex = next(h for h in game.hexes if h.coordinate != current_location)

    initial_total = current_player.resources.total()
    target_initial = target_with_resources.resources.total()

    updated_game = move_conquistador(
        game,
        current_player.id,
        target_hex.coordinate,
        target_with_resources.id,
    )

    # Verify stealing occurred
    updated_current = updated_game.get_player_by_id(current_player.id)
    updated_target = updated_game.get_player_by_id(target_player.id)

    assert updated_current is not None
    assert updated_target is not None

    # Current player should have gained 1 resource
    assert updated_current.resources.total() == initial_total + 1
    # Target should have lost 1 resource
    assert updated_target.resources.total() == target_initial - 1


def test_players_discard_resources_if_they_have_more_than_7_cards(
    client: testclient.TestClient,
) -> None:
    """Test that players with >7 cards must discard half on a 7 roll."""
    game, current_player, other_player = create_game_in_development_after_seven()

    # Give other player 10 resources
    player_with_many = other_player.model_copy(
        update={"resources": Resources(gold=3, stone=3, wood=2, maize=2)}
    )
    updated_players = [
        player_with_many if p.id == other_player.id else p for p in game.players
    ]
    game = game.model_copy(update={"players": updated_players})

    # Check who needs to discard
    discards = handle_seven_roll_discards(game)

    # Player with 10 cards should discard 5
    assert other_player.id in discards
    assert discards[other_player.id] == 5  # 10 // 2 = 5

    # Perform discard
    to_discard = Resources(gold=2, stone=2, wood=1)  # 5 total
    updated_game = discard_resources(game, other_player.id, to_discard)

    # Verify discard
    updated_player = updated_game.get_player_by_id(other_player.id)
    assert updated_player is not None
    assert updated_player.resources.total() == 5  # 10 - 5 = 5


def test_conquistador_cannot_be_moved_without_rolling_seven(
    client: testclient.TestClient,
) -> None:
    """Test that conquistador can't be moved without rolling 7."""
    game = create_game(3, seed=42)

    game, player1 = join_game(game, "Player1")
    game, player2 = join_game(game, "Player2")
    game, player3 = join_game(game, "Player3")

    game = start_game(game)

    # Development phase with non-7 dice roll
    game = game.model_copy(
        update={
            "phase": GamePhase.DEVELOPMENT,
            "current_player_index": 0,
            "last_dice_roll": (3, 3),  # Total = 6, not 7
        }
    )

    target_hex = game.hexes[0]

    with pytest.raises(InvalidActionError):
        move_conquistador(game, player1.id, target_hex.coordinate, None)
