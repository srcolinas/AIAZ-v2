"""Tests for building in game turns."""

import pytest
import fastapi.testclient as testclient

from src.domain import (
    BuildingType,
    GamePhase,
    Resources,
    VertexCoordinate,
    EdgeCoordinate,
    build,
    create_game,
    join_game,
    start_game,
    InsufficientResourcesError,
    BUILDING_COSTS,
)


def create_game_in_development_with_resources(
    resources: Resources,
) -> tuple:
    """Create a game in development phase with specified resources."""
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

    # Give first player the specified resources
    updated_player = game.players[0].model_copy(update={"resources": resources})
    updated_players = [
        updated_player if i == 0 else p for i, p in enumerate(game.players)
    ]
    game = game.model_copy(update={"players": updated_players})

    return game, updated_player


@pytest.mark.parametrize(
    "building_type,cost",
    [
        (BuildingType.BOHIO, BUILDING_COSTS[BuildingType.BOHIO]),
        (BuildingType.STONE_PATH, BUILDING_COSTS[BuildingType.STONE_PATH]),
    ],
)
def test_active_player_can_build_buildings_with_correct_resources(
    building_type: BuildingType,
    cost: Resources,
    client: testclient.TestClient,
) -> None:
    """Test that active player can build with correct resources."""
    from src.domain import Building

    game, player = create_game_in_development_with_resources(cost)

    # Get a valid hex coordinate
    hex_coord = game.hexes[0].coordinate

    # First, place initial infrastructure so player can build
    # In development phase, new buildings must connect to existing network
    initial_bohio = Building(
        building_type=BuildingType.BOHIO,
        location=VertexCoordinate(hex_coord=hex_coord, direction=0),
        player_id=player.id,
    )
    initial_path = Building(
        building_type=BuildingType.STONE_PATH,
        location=EdgeCoordinate(hex_coord=hex_coord, direction=0),
        player_id=player.id,
    )
    game = game.model_copy(update={"buildings": [initial_bohio, initial_path]})

    # Place building at appropriate location (connected to existing network)
    if building_type == BuildingType.STONE_PATH:
        location: VertexCoordinate | EdgeCoordinate = EdgeCoordinate(
            hex_coord=hex_coord,
            direction=1,  # Adjacent to existing path
        )
    else:
        location = VertexCoordinate(
            hex_coord=hex_coord, direction=2
        )  # Different vertex

    updated_game = build(game, player.id, building_type, location)

    # Verify building was placed (now have 3 buildings)
    assert len(updated_game.buildings) == 3
    new_building = updated_game.buildings[-1]
    assert new_building.building_type == building_type
    assert new_building.player_id == player.id

    # Verify resources were deducted
    updated_player = updated_game.get_player_by_id(player.id)
    assert updated_player is not None
    assert updated_player.resources.stone == 0
    assert updated_player.resources.wood == 0


@pytest.mark.parametrize(
    "building_type,cost",
    [
        (BuildingType.BOHIO, BUILDING_COSTS[BuildingType.BOHIO]),
        (BuildingType.STONE_PATH, BUILDING_COSTS[BuildingType.STONE_PATH]),
    ],
)
def test_active_player_cannot_build_buildings_with_incorrect_resources(
    building_type: BuildingType,
    cost: Resources,
    client: testclient.TestClient,
) -> None:
    """Test that active player cannot build without enough resources."""
    from src.domain import Building

    # Give player no resources
    game, player = create_game_in_development_with_resources(Resources())

    # Get a valid hex coordinate
    hex_coord = game.hexes[0].coordinate

    # First, place initial infrastructure so player can build
    initial_bohio = Building(
        building_type=BuildingType.BOHIO,
        location=VertexCoordinate(hex_coord=hex_coord, direction=0),
        player_id=player.id,
    )
    initial_path = Building(
        building_type=BuildingType.STONE_PATH,
        location=EdgeCoordinate(hex_coord=hex_coord, direction=0),
        player_id=player.id,
    )
    game = game.model_copy(update={"buildings": [initial_bohio, initial_path]})

    # Try to place building (connected to existing network)
    if building_type == BuildingType.STONE_PATH:
        location: VertexCoordinate | EdgeCoordinate = EdgeCoordinate(
            hex_coord=hex_coord, direction=1
        )
    else:
        location = VertexCoordinate(hex_coord=hex_coord, direction=2)

    with pytest.raises(InsufficientResourcesError):
        build(game, player.id, building_type, location)


def test_templo_requires_existing_bohio(client: testclient.TestClient) -> None:
    """Test that Templo can only be built where a Bohío exists."""
    from src.domain import InvalidActionError

    # Give player resources for Templo
    templo_cost = BUILDING_COSTS[BuildingType.TEMPLO]
    game, player = create_game_in_development_with_resources(templo_cost)

    hex_coord = game.hexes[0].coordinate
    location = VertexCoordinate(hex_coord=hex_coord, direction=0)

    # Try to build Templo without existing Bohío
    with pytest.raises(InvalidActionError):
        build(game, player.id, BuildingType.TEMPLO, location)


def test_templo_can_be_built_on_existing_bohio(
    client: testclient.TestClient,
) -> None:
    """Test that Templo can be built to upgrade an existing Bohío."""
    from src.domain import Building

    # Give player resources for Templo
    templo_cost = BUILDING_COSTS[BuildingType.TEMPLO]
    game, player = create_game_in_development_with_resources(templo_cost)

    hex_coord = game.hexes[0].coordinate
    location = VertexCoordinate(hex_coord=hex_coord, direction=0)

    # First place a Bohío
    bohio = Building(
        building_type=BuildingType.BOHIO,
        location=location,
        player_id=player.id,
    )
    game = game.model_copy(update={"buildings": [bohio]})

    # Now build Templo
    updated_game = build(game, player.id, BuildingType.TEMPLO, location)

    # Verify Bohío was replaced with Templo
    assert len(updated_game.buildings) == 1
    assert updated_game.buildings[0].building_type == BuildingType.TEMPLO
