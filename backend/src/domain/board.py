"""Board generation and validation for Teyuna game."""

from __future__ import annotations

import random

from .models import Hex, HexCoordinate, HexType


# Standard board layout coordinates (19-hex Catan-style board)
# Using axial coordinates (q, r)
BOARD_COORDINATES: list[tuple[int, int]] = [
    # Row 0 (top) - 3 hexes
    (0, -2),
    (1, -2),
    (2, -2),
    # Row 1 - 4 hexes
    (-1, -1),
    (0, -1),
    (1, -1),
    (2, -1),
    # Row 2 (middle) - 5 hexes
    (-2, 0),
    (-1, 0),
    (0, 0),
    (1, 0),
    (2, 0),
    # Row 3 - 4 hexes
    (-2, 1),
    (-1, 1),
    (0, 1),
    (1, 1),
    # Row 4 (bottom) - 3 hexes
    (-2, 2),
    (-1, 2),
    (0, 2),
]

# Resource distribution for the board
# 4 Selva (Wood), 4 Tierras Altas (Cotton), 4 Valles (Maize),
# 3 Sierra (Gold), 3 Canteras (Stone), 1 Desert
HEX_DISTRIBUTION: list[HexType] = [
    HexType.SELVA,
    HexType.SELVA,
    HexType.SELVA,
    HexType.SELVA,
    HexType.TIERRAS_ALTAS,
    HexType.TIERRAS_ALTAS,
    HexType.TIERRAS_ALTAS,
    HexType.TIERRAS_ALTAS,
    HexType.VALLES,
    HexType.VALLES,
    HexType.VALLES,
    HexType.VALLES,
    HexType.SIERRA,
    HexType.SIERRA,
    HexType.SIERRA,
    HexType.CANTERAS,
    HexType.CANTERAS,
    HexType.CANTERAS,
    HexType.DESERT,
]

# Number tokens to place on hexes (excluding the desert)
# Distributed by probability - more common numbers appear more often
NUMBER_TOKENS: list[int] = [
    2,  # 1 occurrence
    3,
    3,  # 2 occurrences
    4,
    4,  # 2 occurrences
    5,
    5,  # 2 occurrences
    6,
    6,  # 2 occurrences
    8,
    8,  # 2 occurrences
    9,
    9,  # 2 occurrences
    10,
    10,  # 2 occurrences
    11,
    11,  # 2 occurrences
    12,  # 1 occurrence
]


def generate_board(seed: int | None = None) -> tuple[list[Hex], HexCoordinate]:
    """Generate a randomized game board.

    Args:
        seed: Optional random seed for reproducible board generation.

    Returns:
        Tuple of (list of hexes, desert coordinate).
    """
    if seed is not None:
        random.seed(seed)

    # Shuffle hex types and number tokens
    hex_types = HEX_DISTRIBUTION.copy()
    random.shuffle(hex_types)

    number_tokens = NUMBER_TOKENS.copy()
    random.shuffle(number_tokens)

    hexes: list[Hex] = []
    desert_coordinate: HexCoordinate | None = None
    token_index = 0

    for i, (q, r) in enumerate(BOARD_COORDINATES):
        coordinate = HexCoordinate(q=q, r=r)
        hex_type = hex_types[i]

        if hex_type == HexType.DESERT:
            # Desert doesn't get a number token
            hexes.append(
                Hex(
                    coordinate=coordinate,
                    hex_type=hex_type,
                    number_token=None,
                )
            )
            desert_coordinate = coordinate
        else:
            # Assign number token to resource hexes
            hexes.append(
                Hex(
                    coordinate=coordinate,
                    hex_type=hex_type,
                    number_token=number_tokens[token_index],
                )
            )
            token_index += 1

    if desert_coordinate is None:
        raise ValueError("Board must have exactly one desert hex")

    return hexes, desert_coordinate


def get_adjacent_hexes(coord: HexCoordinate) -> list[HexCoordinate]:
    """Get the coordinates of all hexes adjacent to the given hex.

    Args:
        coord: The hex coordinate to find neighbors for.

    Returns:
        List of adjacent hex coordinates.
    """
    # Axial coordinate neighbor directions
    directions = [
        (1, 0),  # East
        (1, -1),  # Northeast
        (0, -1),  # Northwest
        (-1, 0),  # West
        (-1, 1),  # Southwest
        (0, 1),  # Southeast
    ]
    return [HexCoordinate(q=coord.q + dq, r=coord.r + dr) for dq, dr in directions]


def get_valid_board_coordinates() -> set[HexCoordinate]:
    """Get the set of valid board coordinates."""
    return {HexCoordinate(q=q, r=r) for q, r in BOARD_COORDINATES}


def is_valid_coordinate(coord: HexCoordinate) -> bool:
    """Check if a coordinate is valid on the board."""
    return (coord.q, coord.r) in BOARD_COORDINATES


def get_hex_count_by_type() -> dict[HexType, int]:
    """Get the expected count of each hex type."""
    counts: dict[HexType, int] = {}
    for hex_type in HEX_DISTRIBUTION:
        counts[hex_type] = counts.get(hex_type, 0) + 1
    return counts


def get_number_token_count() -> dict[int, int]:
    """Get the expected count of each number token."""
    counts: dict[int, int] = {}
    for number in NUMBER_TOKENS:
        counts[number] = counts.get(number, 0) + 1
    return counts


def validate_board(hexes: list[Hex]) -> list[str]:
    """Validate a board configuration.

    Args:
        hexes: The list of hexes to validate.

    Returns:
        List of validation error messages (empty if valid).
    """
    errors: list[str] = []

    # Check total count
    if len(hexes) != len(BOARD_COORDINATES):
        errors.append(f"Expected {len(BOARD_COORDINATES)} hexes, got {len(hexes)}")

    # Check coordinates are unique and valid
    coords = set()
    for hex_ in hexes:
        if hex_.coordinate in coords:
            errors.append(f"Duplicate coordinate: {hex_.coordinate}")
        coords.add(hex_.coordinate)

        if not is_valid_coordinate(hex_.coordinate):
            errors.append(f"Invalid coordinate: {hex_.coordinate}")

    # Check hex type distribution
    actual_counts: dict[HexType, int] = {}
    for hex_ in hexes:
        actual_counts[hex_.hex_type] = actual_counts.get(hex_.hex_type, 0) + 1

    expected_counts = get_hex_count_by_type()
    for hex_type, expected in expected_counts.items():
        actual = actual_counts.get(hex_type, 0)
        if actual != expected:
            errors.append(f"Expected {expected} {hex_type.value} hexes, got {actual}")

    # Check number tokens
    number_tokens = [h.number_token for h in hexes if h.number_token is not None]
    if len(number_tokens) != len(NUMBER_TOKENS):
        errors.append(
            f"Expected {len(NUMBER_TOKENS)} number tokens, got {len(number_tokens)}"
        )

    actual_token_counts: dict[int, int] = {}
    for token in number_tokens:
        actual_token_counts[token] = actual_token_counts.get(token, 0) + 1

    expected_token_counts = get_number_token_count()
    for token, expected in expected_token_counts.items():
        actual = actual_token_counts.get(token, 0)
        if actual != expected:
            errors.append(
                f"Expected {expected} tokens with number {token}, got {actual}"
            )

    # Check no 7 tokens (7 triggers conquistador, not on board)
    if 7 in actual_token_counts:
        errors.append("Number 7 should not appear on the board")

    # Check desert has no number
    for hex_ in hexes:
        if hex_.hex_type == HexType.DESERT and hex_.number_token is not None:
            errors.append("Desert hex should not have a number token")
        elif hex_.hex_type != HexType.DESERT and hex_.number_token is None:
            errors.append(f"Non-desert hex at {hex_.coordinate} missing number token")

    return errors
