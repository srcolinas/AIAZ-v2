"""Game strategy and heuristics for the AI player."""

from __future__ import annotations

import random
from typing import TYPE_CHECKING

from .models import (
    BUILDING_COSTS,
    DEVELOPMENT_CARD_COST,
    BuildingType,
    CardType,
    GamePhase,
    GameState,
    HexCoordinate,
    PlayerResources,
    ResourceType,
    Resources,
)


def evaluate_game_state(
    game_state: GameState, player_id: str, resources: PlayerResources
) -> dict[str, float]:
    """Evaluate the current game state for the player.

    Returns a dictionary with various scores for decision making.
    """
    player = next((p for p in game_state.players if p.id == player_id), None)
    if not player:
        return {}

    scores: dict[str, float] = {
        "victory_points": float(player.victory_points),
        "resource_total": float(resources.resources.total()),
        "card_count": float(len(resources.development_cards)),
        "position_score": 0.0,
    }

    # Calculate position score based on buildings
    my_buildings = [b for b in game_state.buildings if b.player_id == player_id]
    scores["building_count"] = float(len(my_buildings))

    # Bonus for longest path/largest army
    if game_state.longest_path_player_id == player_id:
        scores["position_score"] += 2.0
    if game_state.largest_army_player_id == player_id:
        scores["position_score"] += 2.0

    return scores


def should_roll_dice(game_state: GameState, player_id: str) -> bool:
    """Determine if the player should roll the dice."""
    return (
        game_state.phase == GamePhase.DEVELOPMENT
        and game_state.current_player_id == player_id
        and game_state.last_dice_roll is None
    )


def should_end_turn(game_state: GameState, player_id: str) -> bool:
    """Determine if the player should end their turn."""
    return (
        game_state.phase == GamePhase.DEVELOPMENT
        and game_state.current_player_id == player_id
        and game_state.last_dice_roll is not None
    )


def get_best_building_action(
    game_state: GameState, player_id: str, resources: PlayerResources
) -> tuple[BuildingType, int, int, int] | None:
    """Determine the best building to construct.

    Returns (building_type, hex_q, hex_r, direction) or None.
    """
    player_resources = resources.resources

    # Priority: Temple > Settlement > Road
    if player_resources.can_afford(BUILDING_COSTS[BuildingType.TEMPLO]):
        # Look for a settlement to upgrade
        my_settlements = [
            b
            for b in game_state.buildings
            if b.player_id == player_id and b.type == BuildingType.BOHIO
        ]
        if my_settlements:
            settlement = my_settlements[0]
            return (
                BuildingType.TEMPLO,
                settlement.location.hex_q,
                settlement.location.hex_r,
                settlement.location.direction,
            )

    if player_resources.can_afford(BUILDING_COSTS[BuildingType.BOHIO]):
        # Find a good location for a new settlement
        location = find_settlement_location(game_state, player_id)
        if location:
            return (BuildingType.BOHIO, location[0], location[1], location[2])

    if player_resources.can_afford(BUILDING_COSTS[BuildingType.STONE_PATH]):
        # Find a good location for a road
        location = find_road_location(game_state, player_id)
        if location:
            return (BuildingType.STONE_PATH, location[0], location[1], location[2])

    return None


def find_settlement_location(
    game_state: GameState, player_id: str
) -> tuple[int, int, int] | None:
    """Find a good location for a new settlement.

    Returns (hex_q, hex_r, direction) or None.
    """
    # Get hexes with good numbers (6, 8 are best, then 5, 9, etc.)
    good_hexes = sorted(
        [h for h in game_state.hexes if h.number_token is not None],
        key=lambda h: abs((h.number_token or 7) - 7),
    )

    # Try to find an unoccupied vertex
    occupied_vertices: set[tuple[int, int, int]] = set()
    for building in game_state.buildings:
        if building.location.is_vertex:
            occupied_vertices.add(
                (
                    building.location.hex_q,
                    building.location.hex_r,
                    building.location.direction,
                )
            )

    # Try each vertex of good hexes
    for hex_ in good_hexes[:5]:  # Top 5 hexes
        for direction in range(6):
            loc = (hex_.q, hex_.r, direction)
            if loc not in occupied_vertices:
                # Check distance rule (simplified)
                too_close = False
                for occ in occupied_vertices:
                    if occ[0] == loc[0] and occ[1] == loc[1]:
                        if abs(occ[2] - loc[2]) <= 1 or abs(occ[2] - loc[2]) >= 5:
                            too_close = True
                            break
                if not too_close:
                    return loc

    return None


def find_road_location(
    game_state: GameState, player_id: str
) -> tuple[int, int, int] | None:
    """Find a good location for a new road.

    Returns (hex_q, hex_r, direction) or None.
    """
    # Find existing roads/settlements for this player
    my_buildings = [b for b in game_state.buildings if b.player_id == player_id]

    if not my_buildings:
        return None

    # Get occupied edges
    occupied_edges: set[tuple[int, int, int]] = set()
    for building in game_state.buildings:
        if not building.location.is_vertex:
            occupied_edges.add(
                (
                    building.location.hex_q,
                    building.location.hex_r,
                    building.location.direction,
                )
            )

    # Try to extend from existing buildings
    for building in my_buildings:
        for direction in range(6):
            loc = (building.location.hex_q, building.location.hex_r, direction)
            if loc not in occupied_edges:
                return loc

    return None


def get_bank_trade_action(
    resources: PlayerResources,
) -> tuple[ResourceType, ResourceType] | None:
    """Determine if and what to trade with the bank.

    Returns (give_resource, receive_resource) or None.
    """
    player_resources = resources.resources

    # Find resources we have 4+ of
    surplus: list[ResourceType] = []
    for resource in ResourceType:
        if player_resources.__getattribute__(resource.value) >= 4:
            surplus.append(resource)

    if not surplus:
        return None

    # Find resources we need most
    needs: list[ResourceType] = []

    # Check what we need for buildings
    for building_type, cost in BUILDING_COSTS.items():
        for resource in ResourceType:
            cost_val = cost.__getattribute__(resource.value)
            have_val = player_resources.__getattribute__(resource.value)
            if cost_val > have_val and resource not in needs:
                needs.append(resource)

    if not needs:
        # Default to needing gold (for temples)
        needs = [ResourceType.GOLD]

    # Trade surplus for need (avoiding trading what we need)
    for give in surplus:
        for receive in needs:
            if give != receive:
                return (give, receive)

    return None


def should_buy_card(resources: PlayerResources) -> bool:
    """Determine if the player should buy a development card."""
    return resources.resources.can_afford(DEVELOPMENT_CARD_COST)


def get_conquistador_target(
    game_state: GameState, player_id: str
) -> tuple[int, int, str | None]:
    """Determine where to move the conquistador and who to steal from.

    Returns (hex_q, hex_r, steal_from_player_id or None).
    """
    # Find hexes with opponent buildings
    targets: list[tuple[int, int, str]] = []

    for building in game_state.buildings:
        if building.player_id != player_id and building.location.is_vertex:
            # Find the corresponding hex
            for hex_ in game_state.hexes:
                if (
                    hex_.q == building.location.hex_q
                    and hex_.r == building.location.hex_r
                    and hex_.number_token is not None
                ):
                    # Prefer hexes with good numbers (6, 8)
                    targets.append(
                        (hex_.q, hex_.r, building.player_id)
                    )

    if targets:
        # Sort by number value (prefer 6 and 8)
        targets.sort(
            key=lambda t: abs(
                (
                    next(
                        (h.number_token for h in game_state.hexes if h.q == t[0] and h.r == t[1]),
                        7,
                    )
                    or 7
                )
                - 7
            )
        )
        return targets[0]

    # Default: move to desert
    if game_state.desert_location:
        return (game_state.desert_location.q, game_state.desert_location.r, None)

    # Fallback: any hex
    return (game_state.hexes[0].q, game_state.hexes[0].r, None)


def get_discard_resources(
    resources: PlayerResources, discard_count: int
) -> dict[str, int]:
    """Determine which resources to discard.

    Returns dict of resource_name -> count to discard.
    """
    player_resources = resources.resources
    to_discard: dict[str, int] = {
        "gold": 0,
        "stone": 0,
        "cotton": 0,
        "maize": 0,
        "wood": 0,
    }

    remaining = discard_count

    # Prioritize keeping resources we need for buildings
    # Discard excess of any single resource first
    resource_counts = [
        ("gold", player_resources.gold),
        ("stone", player_resources.stone),
        ("cotton", player_resources.cotton),
        ("maize", player_resources.maize),
        ("wood", player_resources.wood),
    ]

    # Sort by count (discard from resources we have most of)
    resource_counts.sort(key=lambda x: -x[1])

    for resource, count in resource_counts:
        if remaining <= 0:
            break
        can_discard = min(count - to_discard[resource], remaining)
        if can_discard > 0:
            to_discard[resource] += can_discard
            remaining -= can_discard

    return to_discard
