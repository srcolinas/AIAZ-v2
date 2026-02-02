"""Tests for game creation endpoint."""

import uuid

import fastapi.testclient as testclient
import pytest

from src.domain import HEX_DISTRIBUTION, NUMBER_TOKENS, HexType


@pytest.mark.parametrize("num_players", [3, 4])
def test_game_is_created_successfully(
    num_players: int, client: testclient.TestClient
) -> None:
    """Test that a game can be created with valid player count."""
    response = client.post("/games", json={"num_players": num_players})

    assert response.status_code == 201
    data = response.json()
    assert "id" in data
    assert data["max_players"] == num_players


@pytest.mark.parametrize("num_players", [-1, 0, 2, 5])
def test_game_cannot_be_created_with_invalid_number_of_players(
    num_players: int, client: testclient.TestClient
) -> None:
    """Test that a game cannot be created with invalid player count."""
    response = client.post("/games", json={"num_players": num_players})

    assert response.status_code == 422  # Validation error


def test_game_created_doesnot_have_an_active_player(
    client: testclient.TestClient,
) -> None:
    """Test that a newly created game has no active player."""
    response = client.post("/games", json={"num_players": 3})

    assert response.status_code == 201
    data = response.json()
    assert data["current_player_id"] is None


def test_game_created_provides_id(client: testclient.TestClient) -> None:
    """Test that created game has a valid UUID4 ID."""
    response = client.post("/games", json={"num_players": 3})

    assert response.status_code == 201
    data = response.json()
    # Verify it's a valid UUID
    game_id = uuid.UUID(data["id"])
    assert game_id.version == 4


def test_game_created_provides_hexes_with_right_locations(
    client: testclient.TestClient,
) -> None:
    """Test that created game has hexes with unique valid locations."""
    response = client.post("/games", json={"num_players": 3})

    assert response.status_code == 201
    data = response.json()

    hexes = data["hexes"]
    # Standard board has 19 hexes
    assert len(hexes) == 19

    # Check all locations are unique
    locations = [(h["q"], h["r"]) for h in hexes]
    assert len(locations) == len(set(locations))


def test_game_created_with_right_ammount_of_hexes_per_type(
    client: testclient.TestClient,
) -> None:
    """Test that created game has correct distribution of hex types."""
    response = client.post("/games", json={"num_players": 3})

    assert response.status_code == 201
    data = response.json()

    hexes = data["hexes"]

    # Count hex types
    type_counts: dict[str, int] = {}
    for hex_ in hexes:
        hex_type = hex_["hex_type"]
        type_counts[hex_type] = type_counts.get(hex_type, 0) + 1

    # Expected distribution based on HEX_DISTRIBUTION
    expected_counts: dict[str, int] = {}
    for ht in HEX_DISTRIBUTION:
        expected_counts[ht.value] = expected_counts.get(ht.value, 0) + 1

    assert type_counts == expected_counts


def test_game_created_provides_hexes_with_right_numbers(
    client: testclient.TestClient,
) -> None:
    """Test that created game has correct number tokens on hexes."""
    response = client.post("/games", json={"num_players": 3})

    assert response.status_code == 201
    data = response.json()

    hexes = data["hexes"]

    # Get all number tokens (excluding None for desert)
    number_tokens = [h["number_token"] for h in hexes if h["number_token"] is not None]

    # Should have 18 number tokens (19 hexes - 1 desert)
    assert len(number_tokens) == 18

    # Count token distribution
    token_counts: dict[int, int] = {}
    for token in number_tokens:
        token_counts[token] = token_counts.get(token, 0) + 1

    # Expected distribution from NUMBER_TOKENS
    expected_counts: dict[int, int] = {}
    for token in NUMBER_TOKENS:
        expected_counts[token] = expected_counts.get(token, 0) + 1

    assert token_counts == expected_counts

    # No 7 on the board
    assert 7 not in token_counts


def test_game_created_has_empty_player_list(client: testclient.TestClient) -> None:
    """Test that newly created game has no players."""
    response = client.post("/games", json={"num_players": 3})

    assert response.status_code == 201
    data = response.json()
    assert data["players"] == []


def test_game_created_with_conquistator_and_desert_in_same_location(
    client: testclient.TestClient,
) -> None:
    """Test that conquistador starts on the desert hex."""
    response = client.post("/games", json={"num_players": 3})

    assert response.status_code == 201
    data = response.json()

    assert data["desert_location"] is not None
    assert data["conquistador_location"] is not None
    assert data["desert_location"] == data["conquistador_location"]


def test_game_created_with_desert_location_different_from_any_hex_location(
    client: testclient.TestClient,
) -> None:
    """Test that desert is in a valid board position (part of the hex grid)."""
    response = client.post("/games", json={"num_players": 3})

    assert response.status_code == 201
    data = response.json()

    desert_loc = data["desert_location"]
    hexes = data["hexes"]

    # Desert location should match exactly one hex (the desert hex)
    # All non-desert hexes should have different locations
    non_desert_hexes = [h for h in hexes if h["hex_type"] != HexType.DESERT.value]

    # Desert should not be at the same location as any resource hex
    for hex_ in non_desert_hexes:
        assert (hex_["q"], hex_["r"]) != (desert_loc["q"], desert_loc["r"])


def test_game_created_starts_with_zero_viewers(client: testclient.TestClient) -> None:
    """Test that newly created game has no viewers."""
    response = client.post("/games", json={"num_players": 3})

    assert response.status_code == 201
    data = response.json()
    assert data["viewers_count"] == 0
