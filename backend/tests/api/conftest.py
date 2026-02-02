"""Test fixtures for API tests."""

from collections.abc import Generator
from typing import Any
import uuid

import fastapi
import fastapi.testclient as testclient
import pytest

from src import dependencies
from src.main import app as _app


@pytest.fixture
def app() -> fastapi.FastAPI:
    """Get the FastAPI application."""
    return _app


@pytest.fixture
def client(app: fastapi.FastAPI) -> Generator[testclient.TestClient, Any, None]:
    """Get a test client with a fresh game store."""
    # Reset game store before each test
    dependencies.reset_game_store()
    client_ = testclient.TestClient(app)
    yield client_
    app.dependency_overrides.clear()
    dependencies.reset_game_store()


@pytest.fixture
def game_id(client: testclient.TestClient) -> uuid.UUID:
    """Create a game and return its ID."""
    response = client.post("/games", json={"num_players": 3})
    assert response.status_code == 201
    return uuid.UUID(response.json()["id"])


@pytest.fixture
def game_id_4_players(client: testclient.TestClient) -> uuid.UUID:
    """Create a 4-player game and return its ID."""
    response = client.post("/games", json={"num_players": 4})
    assert response.status_code == 201
    return uuid.UUID(response.json()["id"])


@pytest.fixture
def player_tokens(client: testclient.TestClient, game_id: uuid.UUID) -> list[str]:
    """Join 3 players to a game and return their tokens."""
    tokens = []
    for i in range(3):
        response = client.post(
            f"/games/{game_id}/join",
            json={"username": f"Player{i + 1}"},
        )
        assert response.status_code == 200
        tokens.append(response.json()["token"])
    return tokens


@pytest.fixture
def player_tokens_4(
    client: testclient.TestClient, game_id_4_players: uuid.UUID
) -> list[str]:
    """Join 4 players to a 4-player game and return their tokens."""
    tokens = []
    for i in range(4):
        response = client.post(
            f"/games/{game_id_4_players}/join",
            json={"username": f"Player{i + 1}"},
        )
        assert response.status_code == 200
        tokens.append(response.json()["token"])
    return tokens


@pytest.fixture
def started_game(
    client: testclient.TestClient, game_id: uuid.UUID, player_tokens: list[str]
) -> tuple[uuid.UUID, list[str]]:
    """Create and start a game with 3 players."""
    # Start the game
    response = client.post(
        f"/games/{game_id}/start",
        headers={"Authorization": f"Bearer {player_tokens[0]}"},
    )
    assert response.status_code == 200
    return game_id, player_tokens


def get_auth_header(token: str) -> dict[str, str]:
    """Create an authorization header from a token."""
    return {"Authorization": f"Bearer {token}"}
