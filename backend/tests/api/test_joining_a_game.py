"""Tests for joining a game."""

import uuid

import fastapi.testclient as testclient
import pytest
from jose import jwt

from src import dependencies


@pytest.mark.parametrize("num_players", [1, 2, 3])
def test_players_can_join_game(
    num_players: int, client: testclient.TestClient, game_id: uuid.UUID
) -> None:
    """Test that players can join a game up to the max player count."""
    for i in range(num_players):
        response = client.post(
            f"/games/{game_id}/join",
            json={"username": f"Player{i + 1}"},
        )
        assert response.status_code == 200
        data = response.json()
        assert "token" in data
        assert data["username"] == f"Player{i + 1}"


def test_game_joined_provides_player_jwt_token(
    client: testclient.TestClient, game_id: uuid.UUID
) -> None:
    """Test that joining a game returns a valid JWT token."""
    response = client.post(
        f"/games/{game_id}/join",
        json={"username": "TestPlayer"},
    )

    assert response.status_code == 200
    data = response.json()

    # Verify token is present
    assert "token" in data
    token = data["token"]

    # Verify it's a valid JWT (can be decoded)
    settings = dependencies.settings()
    payload = jwt.decode(
        token, settings.jwt_secret, algorithms=[settings.jwt_algorithm]
    )

    assert payload["username"] == "TestPlayer"
    assert payload["game_id"] == str(game_id)
    assert "player_id" in payload
    assert "exp" in payload


def test_400_error_when_joining_with_already_used_username(
    client: testclient.TestClient, game_id: uuid.UUID
) -> None:
    """Test that duplicate usernames are rejected."""
    # First player joins
    response1 = client.post(
        f"/games/{game_id}/join",
        json={"username": "DuplicateName"},
    )
    assert response1.status_code == 200

    # Second player tries same username
    response2 = client.post(
        f"/games/{game_id}/join",
        json={"username": "DuplicateName"},
    )
    assert response2.status_code == 400
    assert "already taken" in response2.json()["detail"].lower()


def test_400_error_when_there_are_already_max_players(
    client: testclient.TestClient, game_id: uuid.UUID
) -> None:
    """Test that joining a full game is rejected."""
    # The game_id fixture creates a 3-player game
    # Join 3 players
    for i in range(3):
        response = client.post(
            f"/games/{game_id}/join",
            json={"username": f"Player{i + 1}"},
        )
        assert response.status_code == 200

    # Fourth player should be rejected
    response = client.post(
        f"/games/{game_id}/join",
        json={"username": "ExtraPlayer"},
    )
    assert response.status_code == 400
    assert "full" in response.json()["detail"].lower()
