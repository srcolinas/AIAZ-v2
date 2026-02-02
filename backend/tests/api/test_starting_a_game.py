"""Tests for starting a game."""

import uuid

import fastapi.testclient as testclient
import pytest

from tests.api.conftest import get_auth_header


def test_game_cannot_be_started_if_not_created(client: testclient.TestClient) -> None:
    """Test that starting a non-existent game fails."""
    fake_game_id = uuid.uuid4()

    # Create a token for a different game first to get a valid token
    response = client.post("/games", json={"num_players": 3})
    game_id = response.json()["id"]
    join_response = client.post(
        f"/games/{game_id}/join",
        json={"username": "Player1"},
    )
    token = join_response.json()["token"]

    # Try to start a different game
    response = client.post(
        f"/games/{fake_game_id}/start",
        headers=get_auth_header(token),
    )

    # Token validation fails because it's for wrong game
    assert response.status_code == 403


@pytest.mark.parametrize("num_players", [3, 4])
def test_game_can_be_started_if_created_only_with_the_right_number_of_players(
    num_players: int, client: testclient.TestClient
) -> None:
    """Test that a game can only be started with the correct number of players."""
    # Create game
    response = client.post("/games", json={"num_players": num_players})
    assert response.status_code == 201
    game_id = response.json()["id"]

    # Join players
    tokens = []
    for i in range(num_players):
        join_response = client.post(
            f"/games/{game_id}/join",
            json={"username": f"Player{i + 1}"},
        )
        assert join_response.status_code == 200
        tokens.append(join_response.json()["token"])

    # Start game
    response = client.post(
        f"/games/{game_id}/start",
        headers=get_auth_header(tokens[0]),
    )
    assert response.status_code == 200
    assert response.json()["phase"] == "initial_building"


def test_game_cannot_be_started_with_insufficient_players(
    client: testclient.TestClient,
) -> None:
    """Test that a game cannot be started without enough players."""
    # Create 3-player game
    response = client.post("/games", json={"num_players": 3})
    game_id = response.json()["id"]

    # Only join 2 players
    tokens = []
    for i in range(2):
        join_response = client.post(
            f"/games/{game_id}/join",
            json={"username": f"Player{i + 1}"},
        )
        tokens.append(join_response.json()["token"])

    # Try to start
    response = client.post(
        f"/games/{game_id}/start",
        headers=get_auth_header(tokens[0]),
    )
    assert response.status_code == 400


def test_game_starts_in_initial_building_phase(client: testclient.TestClient) -> None:
    """Test that a started game is in initial building phase."""
    # Create and populate game
    response = client.post("/games", json={"num_players": 3})
    game_id = response.json()["id"]

    tokens = []
    for i in range(3):
        join_response = client.post(
            f"/games/{game_id}/join",
            json={"username": f"Player{i + 1}"},
        )
        tokens.append(join_response.json()["token"])

    # Start game
    response = client.post(
        f"/games/{game_id}/start",
        headers=get_auth_header(tokens[0]),
    )

    assert response.status_code == 200
    data = response.json()
    assert data["phase"] == "initial_building"


def test_game_starts_and_player_turns_in_building_phase_are_correct(
    client: testclient.TestClient,
) -> None:
    """Test that player turn order is set correctly after game starts."""
    # Create and populate game
    response = client.post("/games", json={"num_players": 3})
    game_id = response.json()["id"]

    tokens = []
    for i in range(3):
        join_response = client.post(
            f"/games/{game_id}/join",
            json={"username": f"Player{i + 1}"},
        )
        tokens.append(join_response.json()["token"])

    # Start game
    response = client.post(
        f"/games/{game_id}/start",
        headers=get_auth_header(tokens[0]),
    )

    assert response.status_code == 200
    data = response.json()

    # Verify a current player is set
    assert data["current_player_id"] is not None

    # Current player should be one of the players in the game
    player_ids = [p["id"] for p in data["players"]]
    assert data["current_player_id"] in player_ids
