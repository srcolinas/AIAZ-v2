"""Tests for viewing a game via WebSocket."""

import uuid

import fastapi.testclient as testclient
import pytest



def test_game_cannot_be_viewed_if_not_created(client: testclient.TestClient) -> None:
    """Test that viewing a non-existent game fails."""
    fake_game_id = uuid.uuid4()

    with pytest.raises(Exception):
        with client.websocket_connect(f"/games/{fake_game_id}/ws"):
            pass  # Connection should fail


def test_game_created_can_be_viewed_hexes(
    client: testclient.TestClient, game_id: uuid.UUID
) -> None:
    """Test that game hexes can be viewed via WebSocket."""
    # Get game state via REST for comparison
    game_response = client.get(f"/games/{game_id}")
    expected_hexes = game_response.json()["hexes"]

    with client.websocket_connect(f"/games/{game_id}/ws") as websocket:
        # First message is game_state
        data = websocket.receive_json()

        # May receive viewer_count_changed first, then game_state
        if data["type"] == "viewer_count_changed":
            data = websocket.receive_json()

        assert data["type"] == "game_state"
        assert "hexes" in data["data"]

        ws_hexes = data["data"]["hexes"]
        assert len(ws_hexes) == len(expected_hexes)

        # Check hex data matches
        for ws_hex, expected_hex in zip(ws_hexes, expected_hexes, strict=False):
            assert ws_hex["q"] == expected_hex["q"]
            assert ws_hex["r"] == expected_hex["r"]
            assert ws_hex["hex_type"] == expected_hex["hex_type"]
            assert ws_hex["number_token"] == expected_hex["number_token"]


def test_game_created_can_be_viewed_players(
    client: testclient.TestClient, game_id: uuid.UUID
) -> None:
    """Test that empty player list is visible via WebSocket."""
    with client.websocket_connect(f"/games/{game_id}/ws") as websocket:
        data = websocket.receive_json()

        # May receive viewer_count_changed first
        if data["type"] == "viewer_count_changed":
            data = websocket.receive_json()

        assert data["type"] == "game_state"
        assert "players" in data["data"]
        assert data["data"]["players"] == []


def test_game_created_can_be_viewed_conquistator(
    client: testclient.TestClient, game_id: uuid.UUID
) -> None:
    """Test that conquistador location is visible via WebSocket."""
    # Get game state via REST for comparison
    game_response = client.get(f"/games/{game_id}")
    expected_location = game_response.json()["conquistador_location"]

    with client.websocket_connect(f"/games/{game_id}/ws") as websocket:
        data = websocket.receive_json()

        # May receive viewer_count_changed first
        if data["type"] == "viewer_count_changed":
            data = websocket.receive_json()

        assert data["type"] == "game_state"
        assert "conquistador_location" in data["data"]
        assert data["data"]["conquistador_location"] == expected_location


def test_game_created_can_be_viewed_desert(
    client: testclient.TestClient, game_id: uuid.UUID
) -> None:
    """Test that desert location is visible via WebSocket."""
    # Get game state via REST for comparison
    game_response = client.get(f"/games/{game_id}")
    expected_location = game_response.json()["desert_location"]

    with client.websocket_connect(f"/games/{game_id}/ws") as websocket:
        data = websocket.receive_json()

        # May receive viewer_count_changed first
        if data["type"] == "viewer_count_changed":
            data = websocket.receive_json()

        assert data["type"] == "game_state"
        assert "desert_location" in data["data"]
        assert data["data"]["desert_location"] == expected_location


@pytest.mark.parametrize("num_viewers", [1, 2])
def test_when_the_game_is_viewed_its_number_of_viewers_is_incremented(
    num_viewers: int, client: testclient.TestClient, game_id: uuid.UUID
) -> None:
    """Test that viewer count increases with WebSocket connections."""
    # Initial viewer count should be 0
    response = client.get(f"/games/{game_id}")
    assert response.json()["viewers_count"] == 0

    # Connect viewers
    websockets = []
    for _ in range(num_viewers):
        ws = client.websocket_connect(f"/games/{game_id}/ws")
        ws.__enter__()
        # Read initial message
        ws.receive_json()
        websockets.append(ws)

    # Check viewer count increased
    response = client.get(f"/games/{game_id}")
    assert response.json()["viewers_count"] == num_viewers

    # Cleanup
    for ws in websockets:
        ws.__exit__(None, None, None)
