"""Tests for victory point scoring."""

import fastapi.testclient as testclient

from src.domain import (
    Building,
    BuildingType,
    CardType,
    DevelopmentCard,
    Game,
    GamePhase,
    VertexCoordinate,
    EdgeCoordinate,
    create_game,
    join_game,
    start_game,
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


def test_bohio_scores_1_victory_point(client: testclient.TestClient) -> None:
    """Test that each Bohío scores 1 victory point."""
    game = create_game_in_development()
    player = game.players[0]

    # Place a Bohío
    hex_coord = game.hexes[0].coordinate
    bohio = Building(
        building_type=BuildingType.BOHIO,
        location=VertexCoordinate(hex_coord=hex_coord, direction=0),
        player_id=player.id,
    )

    game = game.model_copy(update={"buildings": [bohio]})

    # Calculate victory points
    vp = player.victory_points(
        game.buildings,
        has_longest_path=False,
        has_largest_army=False,
    )

    assert vp == 1


def test_temple_scores_2_victory_points(client: testclient.TestClient) -> None:
    """Test that each Templo scores 2 victory points."""
    game = create_game_in_development()
    player = game.players[0]

    # Place a Templo
    hex_coord = game.hexes[0].coordinate
    templo = Building(
        building_type=BuildingType.TEMPLO,
        location=VertexCoordinate(hex_coord=hex_coord, direction=0),
        player_id=player.id,
    )

    game = game.model_copy(update={"buildings": [templo]})

    # Calculate victory points
    vp = player.victory_points(
        game.buildings,
        has_longest_path=False,
        has_largest_army=False,
    )

    assert vp == 2


def test_longest_path_scores_2_victory_points(client: testclient.TestClient) -> None:
    """Test that longest path bonus scores 2 victory points."""
    game = create_game_in_development()
    player = game.players[0]

    # Player has no buildings but has longest path
    vp = player.victory_points(
        buildings=[],
        has_longest_path=True,
        has_largest_army=False,
    )

    assert vp == 2


def test_largest_army_scores_2_victory_points(client: testclient.TestClient) -> None:
    """Test that largest army bonus scores 2 victory points."""
    game = create_game_in_development()
    player = game.players[0]

    # Player has no buildings but has largest army
    vp = player.victory_points(
        buildings=[],
        has_longest_path=False,
        has_largest_army=True,
    )

    assert vp == 2


def test_certain_wisdom_cards_score_1_victory_point(
    client: testclient.TestClient,
) -> None:
    """Test that Avance Ancestral cards score 1 victory point each."""
    game = create_game_in_development()
    player = game.players[0]

    # Give player a victory point card
    vp_card = DevelopmentCard(card_type=CardType.AVANCE_ANCESTRAL, played=False)

    player_with_card = player.model_copy(update={"development_cards": [vp_card]})

    # Calculate victory points
    vp = player_with_card.victory_points(
        buildings=[],
        has_longest_path=False,
        has_largest_army=False,
    )

    assert vp == 1


def test_combined_scoring(client: testclient.TestClient) -> None:
    """Test that all victory point sources add up correctly."""
    game = create_game_in_development()
    player = game.players[0]

    # Place 2 Bohíos and 1 Templo
    hex1 = game.hexes[0].coordinate
    hex2 = game.hexes[1].coordinate
    hex3 = game.hexes[2].coordinate

    buildings = [
        Building(
            building_type=BuildingType.BOHIO,
            location=VertexCoordinate(hex_coord=hex1, direction=0),
            player_id=player.id,
        ),
        Building(
            building_type=BuildingType.BOHIO,
            location=VertexCoordinate(hex_coord=hex2, direction=0),
            player_id=player.id,
        ),
        Building(
            building_type=BuildingType.TEMPLO,
            location=VertexCoordinate(hex_coord=hex3, direction=0),
            player_id=player.id,
        ),
    ]

    # Give player 2 VP cards
    cards = [
        DevelopmentCard(card_type=CardType.AVANCE_ANCESTRAL, played=False),
        DevelopmentCard(card_type=CardType.AVANCE_ANCESTRAL, played=False),
    ]

    player_with_cards = player.model_copy(update={"development_cards": cards})

    # Calculate: 2 Bohíos (2) + 1 Templo (2) + longest path (2) + largest army (2) + 2 VP cards (2) = 10
    vp = player_with_cards.victory_points(
        buildings=buildings,
        has_longest_path=True,
        has_largest_army=True,
    )

    assert vp == 10  # Win condition!


def test_stone_path_scores_zero_victory_points(
    client: testclient.TestClient,
) -> None:
    """Test that stone paths don't directly score victory points."""
    game = create_game_in_development()
    player = game.players[0]

    # Place multiple stone paths
    hex_coord = game.hexes[0].coordinate
    paths = [
        Building(
            building_type=BuildingType.STONE_PATH,
            location=EdgeCoordinate(hex_coord=hex_coord, direction=i),
            player_id=player.id,
        )
        for i in range(5)
    ]

    # Calculate victory points
    vp = player.victory_points(
        buildings=paths,
        has_longest_path=False,
        has_largest_army=False,
    )

    assert vp == 0
