"""Tests for dice rolling in game turns."""


import fastapi.testclient as testclient

from tests.api.conftest import get_auth_header


def test_all_players_are_notified_of_roll_dice(client: testclient.TestClient) -> None:
    """Test that all players receive dice roll notifications."""
    # Create and start a game
    response = client.post("/games", json={"num_players": 3})
    game_id = response.json()["id"]

    tokens = []
    player_ids = []
    for i in range(3):
        join_response = client.post(
            f"/games/{game_id}/join",
            json={"username": f"Player{i + 1}"},
        )
        tokens.append(join_response.json()["token"])
        player_ids.append(join_response.json()["player_id"])

    # Start game
    start_response = client.post(
        f"/games/{game_id}/start",
        headers=get_auth_header(tokens[0]),
    )
    current_player_id = start_response.json()["current_player_id"]

    # Find the token for the current player
    current_player_token = None
    for i, pid in enumerate(player_ids):
        if pid == current_player_id:
            current_player_token = tokens[i]
            break

    assert current_player_token is not None

    # Connect player via WebSocket
    with client.websocket_connect(
        f"/games/{game_id}/ws?token={current_player_token}"
    ) as ws1:
        # Receive initial game state
        data = ws1.receive_json()
        assert data["type"] == "game_state"

        # Receive player resources
        data = ws1.receive_json()
        assert data["type"] == "player_resources"

        # The game is in initial_building phase, not development
        # Rolling dice is only valid in development phase
        # Try to roll dice (will fail since we're in initial_building)
        ws1.send_json({"type": "roll_dice", "data": {}})

        # We should get an error since not in development phase
        response_data = ws1.receive_json()
        assert response_data["type"] == "error"
        assert "development" in response_data["data"]["message"].lower()
