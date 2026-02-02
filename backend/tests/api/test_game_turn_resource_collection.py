"""Tests for resource collection on dice rolls."""

import pytest
import fastapi.testclient as testclient

from src.domain import (
    Building,
    BuildingType,
    Game,
    GamePhase,
    VertexCoordinate,
    collect_resources,
    create_game,
)


def create_test_game_in_development() -> Game:
    """Helper to create a game in development phase with buildings."""
    game = create_game(3, seed=42)

    # Manually transition to development phase and add players/buildings
    from src.domain import join_game, start_game

    game, player1 = join_game(game, "Player1")
    game, player2 = join_game(game, "Player2")
    game, player3 = join_game(game, "Player3")

    game = start_game(game)

    # Force to development phase for testing
    game = game.model_copy(
        update={
            "phase": GamePhase.DEVELOPMENT,
            "current_player_index": 0,
        }
    )

    return game


@pytest.mark.parametrize("dice_roll", [2, 3, 4, 5, 6, 8, 9, 10, 11, 12])
def test_development_phase_executes_bohio_resource_collection(
    dice_roll: int, client: testclient.TestClient
) -> None:
    """Test that Bohío buildings collect resources on matching dice roll."""
    game = create_test_game_in_development()

    # Find a hex with the specified dice roll
    matching_hexes = game.get_hexes_for_number(dice_roll)

    if not matching_hexes:
        pytest.skip(f"No hex with number {dice_roll} in test game")

    target_hex = matching_hexes[0]
    player = game.players[0]

    # Place a Bohío on a vertex of this hex
    bohio = Building(
        building_type=BuildingType.BOHIO,
        location=VertexCoordinate(hex_coord=target_hex.coordinate, direction=0),
        player_id=player.id,
    )

    game = game.model_copy(update={"buildings": [bohio]})

    # Collect resources
    updated_game = collect_resources(game, dice_roll)

    # Find the updated player
    updated_player = updated_game.get_player_by_id(player.id)
    assert updated_player is not None

    # Verify resource was collected (Bohío collects 1 resource)
    resource = target_hex.produces_resource
    if resource:
        assert updated_player.resources.get(resource) >= 1


@pytest.mark.parametrize("dice_roll", [2, 3, 4, 5, 6, 8, 9, 10, 11, 12])
def test_development_phase_executes_temple_resource_collection(
    dice_roll: int, client: testclient.TestClient
) -> None:
    """Test that Templo buildings collect 2 resources on matching dice roll."""
    game = create_test_game_in_development()

    # Find a hex with the specified dice roll
    matching_hexes = game.get_hexes_for_number(dice_roll)

    if not matching_hexes:
        pytest.skip(f"No hex with number {dice_roll} in test game")

    target_hex = matching_hexes[0]
    player = game.players[0]

    # Place a Templo on a vertex of this hex
    templo = Building(
        building_type=BuildingType.TEMPLO,
        location=VertexCoordinate(hex_coord=target_hex.coordinate, direction=0),
        player_id=player.id,
    )

    game = game.model_copy(update={"buildings": [templo]})

    # Collect resources
    updated_game = collect_resources(game, dice_roll)

    # Find the updated player
    updated_player = updated_game.get_player_by_id(player.id)
    assert updated_player is not None

    # Verify resource was collected (Templo collects 2 resources)
    resource = target_hex.produces_resource
    if resource:
        assert updated_player.resources.get(resource) >= 2


def test_no_resources_collected_on_seven(client: testclient.TestClient) -> None:
    """Test that no resources are collected when 7 is rolled."""
    game = create_test_game_in_development()
    player = game.players[0]

    # Place a Bohío on a hex
    first_hex = game.hexes[0]
    bohio = Building(
        building_type=BuildingType.BOHIO,
        location=VertexCoordinate(hex_coord=first_hex.coordinate, direction=0),
        player_id=player.id,
    )

    game = game.model_copy(update={"buildings": [bohio]})

    # Roll 7 - no collection
    updated_game = collect_resources(game, 7)

    # Resources should not change
    updated_player = updated_game.get_player_by_id(player.id)
    assert updated_player is not None
    assert updated_player.resources == player.resources


def test_conquistador_blocks_resource_collection(
    client: testclient.TestClient,
) -> None:
    """Test that conquistador blocks resource collection from its hex."""
    game = create_test_game_in_development()

    # Find a hex with a number (not desert)
    target_hex = next(h for h in game.hexes if h.number_token is not None)
    player = game.players[0]

    # Place a Bohío on this hex
    bohio = Building(
        building_type=BuildingType.BOHIO,
        location=VertexCoordinate(hex_coord=target_hex.coordinate, direction=0),
        player_id=player.id,
    )

    # Move conquistador to this hex
    game = game.model_copy(
        update={
            "buildings": [bohio],
            "conquistador_coordinate": target_hex.coordinate,
        }
    )

    initial_resources = player.resources

    # Roll the hex's number
    dice_roll = target_hex.number_token
    assert dice_roll is not None

    updated_game = collect_resources(game, dice_roll)

    # Resources should not change (blocked by conquistador)
    updated_player = updated_game.get_player_by_id(player.id)
    assert updated_player is not None
    assert updated_player.resources == initial_resources
