"""Game rules and constants for Teyuna."""

from __future__ import annotations

import uuid

from .models import (
    Building,
    BuildingType,
    CardType,
    EdgeCoordinate,
    Resources,
    VertexCoordinate,
)

# Building costs
BUILDING_COSTS: dict[BuildingType, Resources] = {
    BuildingType.BOHIO: Resources(stone=1, wood=1, cotton=1, maize=1),
    BuildingType.TEMPLO: Resources(gold=3, maize=2),
    BuildingType.STONE_PATH: Resources(stone=1, wood=1),
}

# Development card cost
DEVELOPMENT_CARD_COST = Resources(gold=1, cotton=1, maize=1)

# Victory points per building type
BUILDING_VICTORY_POINTS: dict[BuildingType, int] = {
    BuildingType.BOHIO: 1,
    BuildingType.TEMPLO: 2,
    BuildingType.STONE_PATH: 0,
}

# Special victory point bonuses
LONGEST_PATH_BONUS = 2
LARGEST_ARMY_BONUS = 2

# Minimum requirements for bonuses
MINIMUM_PATH_LENGTH = 5  # Need at least 5 connected roads
MINIMUM_ARMY_SIZE = 3  # Need at least 3 played warrior cards

# Game win condition
VICTORY_POINTS_TO_WIN = 10

# Bank trade ratio (4:1 without ports)
BANK_TRADE_RATIO = 4

# Maximum cards before having to discard on a 7
MAX_CARDS_BEFORE_DISCARD = 7

# Development card distribution
DEVELOPMENT_CARD_DISTRIBUTION: dict[CardType, int] = {
    CardType.GUERRERO_NAOMA: 14,  # Knight/Warrior cards
    CardType.ABUNDANCIA_DE_LA_TIERRA: 2,  # Year of Plenty - take 2 resources
    CardType.SABIDURIA_DEL_MAMA: 2,  # Monopoly
    CardType.NUEVOS_CAMINOS: 2,  # Road Building
    CardType.AVANCE_ANCESTRAL: 5,  # Victory Point cards
}


def get_building_cost(building_type: BuildingType) -> Resources:
    """Get the resource cost for a building type."""
    return BUILDING_COSTS[building_type]


def can_build(resources: Resources, building_type: BuildingType) -> bool:
    """Check if a player can afford to build a specific building."""
    cost = get_building_cost(building_type)
    return resources.can_afford(cost)


def get_victory_points_for_building(building_type: BuildingType) -> int:
    """Get victory points awarded for a building type."""
    return BUILDING_VICTORY_POINTS[building_type]


def calculate_path_length(
    buildings: list[Building], player_id: uuid.UUID, start_edge: EdgeCoordinate
) -> int:
    """Calculate the length of a connected path from a starting edge.

    This is a simplified implementation - a full implementation would need
    to consider the actual graph structure of the board.
    """
    # Get all stone paths for this player
    player_paths = [
        b
        for b in buildings
        if b.player_id == player_id and b.building_type == BuildingType.STONE_PATH
    ]
    return len(player_paths)


def find_longest_path_length(buildings: list[Building], player_id: uuid.UUID) -> int:
    """Find the longest connected path for a player.

    This returns the total number of stone paths owned by the player.
    A more sophisticated implementation would trace actual connectivity.
    """
    player_paths = [
        b
        for b in buildings
        if b.player_id == player_id and b.building_type == BuildingType.STONE_PATH
    ]
    return len(player_paths)


def is_valid_bohio_location(
    location: VertexCoordinate,
    buildings: list[Building],
    player_id: uuid.UUID,
    is_initial_placement: bool = False,
) -> tuple[bool, str]:
    """Check if a location is valid for placing a Bohío.

    Rules:
    - Cannot be placed on an existing building
    - Must be at least 2 edges away from any other settlement (distance rule)
    - After initial placement, must be adjacent to player's own stone path

    Args:
        location: The vertex to place the Bohío
        buildings: All buildings on the board
        player_id: The player attempting to build
        is_initial_placement: Whether this is during initial building phase

    Returns:
        Tuple of (is_valid, error_message)
    """
    # Check if location is already occupied
    for building in buildings:
        if isinstance(building.location, VertexCoordinate):
            if building.location == location:
                return False, "Location already occupied"

    # Check distance rule (no settlements within 2 edges)
    # This is a simplified check - full implementation would use proper adjacency
    for building in buildings:
        if building.building_type in (BuildingType.BOHIO, BuildingType.TEMPLO):
            if isinstance(building.location, VertexCoordinate):
                # Check if vertices are adjacent (simplified)
                if (
                    building.location.hex_coord == location.hex_coord
                    and abs(building.location.direction - location.direction) <= 1
                ):
                    return False, "Too close to another settlement"

    # After initial phase, must be connected to player's road
    if not is_initial_placement:
        player_has_adjacent_path = False
        for building in buildings:
            if (
                building.player_id == player_id
                and building.building_type == BuildingType.STONE_PATH
            ):
                # Check if stone path is adjacent to this vertex (simplified)
                if isinstance(building.location, EdgeCoordinate):
                    if building.location.hex_coord == location.hex_coord:
                        player_has_adjacent_path = True
                        break

        if not player_has_adjacent_path:
            return False, "Must be adjacent to your own stone path"

    return True, ""


def is_valid_stone_path_location(
    location: EdgeCoordinate,
    buildings: list[Building],
    player_id: uuid.UUID,
    is_initial_placement: bool = False,
) -> tuple[bool, str]:
    """Check if a location is valid for placing a stone path.

    Rules:
    - Cannot be placed on an existing path
    - Must connect to player's existing road network or settlement
    - During initial placement, must be adjacent to the just-placed settlement

    Args:
        location: The edge to place the stone path
        buildings: All buildings on the board
        player_id: The player attempting to build
        is_initial_placement: Whether this is during initial building phase

    Returns:
        Tuple of (is_valid, error_message)
    """
    # Check if location is already occupied
    for building in buildings:
        if isinstance(building.location, EdgeCoordinate):
            if building.location == location:
                return False, "Location already occupied"

    # Check connection rules (simplified)
    if not is_initial_placement:
        player_has_connection = False
        for building in buildings:
            if building.player_id == player_id:
                # Check adjacency (simplified)
                if isinstance(building.location, (EdgeCoordinate, VertexCoordinate)):
                    if building.location.hex_coord == location.hex_coord:
                        player_has_connection = True
                        break

        if not player_has_connection:
            return False, "Must connect to your existing network"

    return True, ""


def is_valid_templo_location(
    location: VertexCoordinate,
    buildings: list[Building],
    player_id: uuid.UUID,
) -> tuple[bool, str]:
    """Check if a location is valid for upgrading to a Templo.

    Rules:
    - Must have an existing Bohío at this location owned by the player

    Args:
        location: The vertex to upgrade
        buildings: All buildings on the board
        player_id: The player attempting to build

    Returns:
        Tuple of (is_valid, error_message)
    """
    for building in buildings:
        if isinstance(building.location, VertexCoordinate):
            if building.location == location:
                if building.player_id != player_id:
                    return False, "Cannot upgrade another player's building"
                if building.building_type != BuildingType.BOHIO:
                    return False, "Can only upgrade a Bohío to a Templo"
                return True, ""

    return False, "No Bohío at this location to upgrade"


def create_development_card_deck() -> list[CardType]:
    """Create and shuffle the development card deck."""
    import random

    deck: list[CardType] = []
    for card_type, count in DEVELOPMENT_CARD_DISTRIBUTION.items():
        deck.extend([card_type] * count)
    random.shuffle(deck)
    return deck


def calculate_discard_count(card_count: int) -> int:
    """Calculate how many cards a player must discard when a 7 is rolled.

    If player has more than 7 cards, they must discard half (rounded down).
    """
    if card_count > MAX_CARDS_BEFORE_DISCARD:
        return card_count // 2
    return 0
