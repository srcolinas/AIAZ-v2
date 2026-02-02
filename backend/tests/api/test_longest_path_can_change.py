"""Tests for longest path bonus tracking."""

import fastapi.testclient as testclient

from src.domain import (
    Building,
    BuildingType,
    EdgeCoordinate,
    Game,
    GamePhase,
    create_game,
    join_game,
    start_game,
    update_longest_path,
    find_longest_path_length,
    MINIMUM_PATH_LENGTH,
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


def test_no_longest_path_with_fewer_than_minimum_roads(
    client: testclient.TestClient,
) -> None:
    """Test that no one has longest path with < minimum roads."""
    game = create_game_in_development()

    # No buildings
    assert game.longest_path_player_id is None

    updated_game = update_longest_path(game)
    assert updated_game.longest_path_player_id is None


def test_player_gets_longest_path_at_minimum_threshold(
    client: testclient.TestClient,
) -> None:
    """Test that player gets longest path when reaching minimum roads."""
    game = create_game_in_development()
    player = game.players[0]

    # Create minimum number of stone paths for this player
    hex_coords = [h.coordinate for h in game.hexes[:MINIMUM_PATH_LENGTH]]
    paths = [
        Building(
            building_type=BuildingType.STONE_PATH,
            location=EdgeCoordinate(hex_coord=coord, direction=0),
            player_id=player.id,
        )
        for coord in hex_coords
    ]

    game = game.model_copy(update={"buildings": paths})
    updated_game = update_longest_path(game)

    assert updated_game.longest_path_player_id == player.id


def test_longest_path_switches_when_another_player_builds_more(
    client: testclient.TestClient,
) -> None:
    """Test that longest path switches when another player builds more roads."""
    game = create_game_in_development()
    player1 = game.players[0]
    player2 = game.players[1]

    # Player 1 builds minimum roads
    hex_coords = [h.coordinate for h in game.hexes[:MINIMUM_PATH_LENGTH]]
    p1_paths = [
        Building(
            building_type=BuildingType.STONE_PATH,
            location=EdgeCoordinate(hex_coord=coord, direction=0),
            player_id=player1.id,
        )
        for coord in hex_coords
    ]

    game = game.model_copy(update={"buildings": p1_paths})
    game = update_longest_path(game)

    assert game.longest_path_player_id == player1.id

    # Player 2 builds more roads
    more_hex_coords = [h.coordinate for h in game.hexes[: MINIMUM_PATH_LENGTH + 1]]
    p2_paths = [
        Building(
            building_type=BuildingType.STONE_PATH,
            location=EdgeCoordinate(
                hex_coord=coord, direction=1
            ),  # Different direction
            player_id=player2.id,
        )
        for coord in more_hex_coords
    ]

    game = game.model_copy(update={"buildings": p1_paths + p2_paths})
    game = update_longest_path(game)

    # Longest path should switch to player 2
    assert game.longest_path_player_id == player2.id


def test_find_longest_path_length_counts_roads(
    client: testclient.TestClient,
) -> None:
    """Test that path length is correctly calculated."""
    game = create_game_in_development()
    player = game.players[0]

    # Create some stone paths
    num_paths = 7
    hex_coords = [h.coordinate for h in game.hexes[:num_paths]]
    paths = [
        Building(
            building_type=BuildingType.STONE_PATH,
            location=EdgeCoordinate(hex_coord=coord, direction=0),
            player_id=player.id,
        )
        for coord in hex_coords
    ]

    length = find_longest_path_length(paths, player.id)
    assert length == num_paths


def test_path_length_only_counts_own_roads(
    client: testclient.TestClient,
) -> None:
    """Test that path length only counts player's own roads."""
    game = create_game_in_development()
    player1 = game.players[0]
    player2 = game.players[1]

    # Create paths for both players
    hex_coords = [h.coordinate for h in game.hexes[:6]]

    p1_paths = [
        Building(
            building_type=BuildingType.STONE_PATH,
            location=EdgeCoordinate(hex_coord=coord, direction=0),
            player_id=player1.id,
        )
        for coord in hex_coords[:3]
    ]

    p2_paths = [
        Building(
            building_type=BuildingType.STONE_PATH,
            location=EdgeCoordinate(hex_coord=coord, direction=1),
            player_id=player2.id,
        )
        for coord in hex_coords[3:]
    ]

    all_paths = p1_paths + p2_paths

    p1_length = find_longest_path_length(all_paths, player1.id)
    p2_length = find_longest_path_length(all_paths, player2.id)

    assert p1_length == 3
    assert p2_length == 3
