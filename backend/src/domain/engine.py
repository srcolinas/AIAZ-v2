"""Game engine - core game logic for Teyuna."""

from __future__ import annotations

import random
import uuid
from typing import TYPE_CHECKING

from .board import generate_board, get_adjacent_hexes
from .models import (
    Building,
    BuildingType,
    CardType,
    DevelopmentCard,
    EdgeCoordinate,
    Game,
    GamePhase,
    HexCoordinate,
    Player,
    ResourceType,
    Resources,
    TradeOffer,
    VertexCoordinate,
)
from .rules import (
    BANK_TRADE_RATIO,
    MINIMUM_ARMY_SIZE,
    MINIMUM_PATH_LENGTH,
    VICTORY_POINTS_TO_WIN,
    calculate_discard_count,
    can_build,
    create_development_card_deck,
    find_longest_path_length,
    get_building_cost,
    is_valid_bohio_location,
    is_valid_stone_path_location,
    is_valid_templo_location,
)

if TYPE_CHECKING:
    pass

# Player colors
PLAYER_COLORS = ["#E74C3C", "#3498DB", "#2ECC71", "#F39C12"]


class GameError(Exception):
    """Base exception for game-related errors."""

    pass


class InvalidActionError(GameError):
    """Raised when a player attempts an invalid action."""

    pass


class NotPlayerTurnError(GameError):
    """Raised when a player acts out of turn."""

    pass


class InsufficientResourcesError(GameError):
    """Raised when a player doesn't have enough resources."""

    pass


def create_game(num_players: int, seed: int | None = None) -> Game:
    """Create a new game.

    Args:
        num_players: Number of players (3 or 4).
        seed: Optional seed for deterministic board generation.

    Returns:
        A new Game instance.

    Raises:
        ValueError: If num_players is not 3 or 4.
    """
    if num_players not in (3, 4):
        raise ValueError("Number of players must be 3 or 4")

    # Generate the board
    hexes, desert_coordinate = generate_board(seed)

    # Create the game
    game = Game(
        id=uuid.uuid4(),
        max_players=num_players,
        phase=GamePhase.WAITING_FOR_PLAYERS,
        hexes=hexes,
        desert_coordinate=desert_coordinate,
        conquistador_coordinate=desert_coordinate,  # Starts on desert
        players=[],
        buildings=[],
        development_card_deck=create_development_card_deck(),
        current_player_index=None,
    )

    return game


def join_game(game: Game, username: str) -> tuple[Game, Player]:
    """Add a player to the game.

    Args:
        game: The game to join.
        username: The player's chosen username.

    Returns:
        Tuple of (updated game, new player).

    Raises:
        InvalidActionError: If game is full or already started.
        ValueError: If username is already taken.
    """
    if game.phase != GamePhase.WAITING_FOR_PLAYERS:
        raise InvalidActionError("Cannot join a game that has already started")

    if len(game.players) >= game.max_players:
        raise InvalidActionError("Game is full")

    # Check username uniqueness
    for player in game.players:
        if player.username.lower() == username.lower():
            raise ValueError("Username already taken")

    # Create new player
    player_color = PLAYER_COLORS[len(game.players)]
    new_player = Player(
        id=uuid.uuid4(),
        username=username,
        color=player_color,
        resources=Resources(),
        development_cards=[],
        warriors_played=0,
    )

    # Create new game state with updated players list
    updated_players = game.players.copy()
    updated_players.append(new_player)

    updated_game = game.model_copy(update={"players": updated_players})

    return updated_game, new_player


def start_game(game: Game) -> Game:
    """Start the game, transitioning to initial building phase.

    Args:
        game: The game to start.

    Returns:
        Updated game in initial building phase.

    Raises:
        InvalidActionError: If game doesn't have correct number of players.
    """
    if game.phase != GamePhase.WAITING_FOR_PLAYERS:
        raise InvalidActionError("Game has already started")

    if len(game.players) != game.max_players:
        raise InvalidActionError(
            f"Need exactly {game.max_players} players to start, "
            f"currently have {len(game.players)}"
        )

    # Randomize player order
    player_ids = [p.id for p in game.players]
    random.shuffle(player_ids)

    # In initial building phase, players go in order, then reverse
    # e.g., for 3 players: 1, 2, 3, 3, 2, 1
    initial_turns = player_ids + list(reversed(player_ids))

    return game.model_copy(
        update={
            "phase": GamePhase.INITIAL_BUILDING,
            "initial_building_turns": initial_turns,
            "initial_building_index": 0,
            "current_player_index": game.players.index(
                next(p for p in game.players if p.id == initial_turns[0])
            ),
        }
    )


def get_current_player_id_for_initial_building(game: Game) -> uuid.UUID | None:
    """Get the current player ID during initial building phase."""
    if game.phase != GamePhase.INITIAL_BUILDING:
        return None
    if game.initial_building_index >= len(game.initial_building_turns):
        return None
    return game.initial_building_turns[game.initial_building_index]


def advance_initial_building(game: Game) -> Game:
    """Advance to next player in initial building phase.

    If all players have placed, transition to development phase.
    """
    new_index = game.initial_building_index + 1

    if new_index >= len(game.initial_building_turns):
        # Initial building complete, start development phase
        # First player in the order starts
        first_player_id = game.initial_building_turns[0]
        first_player_index = next(
            i for i, p in enumerate(game.players) if p.id == first_player_id
        )
        return game.model_copy(
            update={
                "phase": GamePhase.DEVELOPMENT,
                "current_player_index": first_player_index,
                "initial_building_index": new_index,
            }
        )

    # Move to next player in initial building
    next_player_id = game.initial_building_turns[new_index]
    next_player_index = next(
        i for i, p in enumerate(game.players) if p.id == next_player_id
    )

    return game.model_copy(
        update={
            "initial_building_index": new_index,
            "current_player_index": next_player_index,
        }
    )


def roll_dice(game: Game, player_id: uuid.UUID) -> tuple[Game, int, int]:
    """Roll the dice for the current player.

    Args:
        game: The current game state.
        player_id: The player rolling.

    Returns:
        Tuple of (updated game, die1, die2).

    Raises:
        NotPlayerTurnError: If it's not the player's turn.
        InvalidActionError: If game is not in development phase.
    """
    if game.phase != GamePhase.DEVELOPMENT:
        raise InvalidActionError("Can only roll dice in development phase")

    if game.current_player is None or game.current_player.id != player_id:
        raise NotPlayerTurnError("It's not your turn")

    die1 = random.randint(1, 6)
    die2 = random.randint(1, 6)
    total = die1 + die2

    updated_game = game.model_copy(update={"last_dice_roll": (die1, die2)})

    # If not 7, collect resources
    if total != 7:
        updated_game = collect_resources(updated_game, total)

    return updated_game, die1, die2


def collect_resources(game: Game, dice_roll: int) -> Game:
    """Distribute resources based on dice roll.

    All players with settlements/cities on hexes with matching number
    receive resources.

    Args:
        game: The current game state.
        dice_roll: The dice total (2-12, excluding 7).

    Returns:
        Updated game with resources distributed.
    """
    if dice_roll == 7:
        return game  # No resource collection on 7

    # Find all hexes with this number
    matching_hexes = game.get_hexes_for_number(dice_roll)

    # Build map of updates per player
    player_updates: dict[uuid.UUID, Resources] = {}
    for player in game.players:
        player_updates[player.id] = player.resources

    for hex_ in matching_hexes:
        # Skip if conquistador is blocking
        if hex_.coordinate == game.conquistador_coordinate:
            continue

        resource = hex_.produces_resource
        if resource is None:
            continue

        # Check for buildings on this hex's vertices
        for building in game.buildings:
            if building.building_type in (BuildingType.BOHIO, BuildingType.TEMPLO):
                if isinstance(building.location, VertexCoordinate):
                    # Check if building is adjacent to this hex
                    if is_building_adjacent_to_hex(building.location, hex_.coordinate):
                        amount = (
                            1 if building.building_type == BuildingType.BOHIO else 2
                        )
                        player_updates[building.player_id] = player_updates[
                            building.player_id
                        ].add(resource, amount)

    # Update all players
    updated_players = []
    for player in game.players:
        updated_players.append(
            player.model_copy(update={"resources": player_updates[player.id]})
        )

    return game.model_copy(update={"players": updated_players})


def is_building_adjacent_to_hex(
    vertex: VertexCoordinate, hex_coord: HexCoordinate
) -> bool:
    """Check if a vertex/building is adjacent to a hex.

    A vertex touches up to 3 hexes in a standard hex grid.
    """
    # The vertex is on this hex
    if vertex.hex_coord == hex_coord:
        return True

    # Check if it's on an adjacent hex (simplified - checks immediate neighbors)
    adjacent = get_adjacent_hexes(hex_coord)
    return vertex.hex_coord in adjacent


def build(
    game: Game,
    player_id: uuid.UUID,
    building_type: BuildingType,
    location: VertexCoordinate | EdgeCoordinate,
) -> Game:
    """Build a structure.

    Args:
        game: The current game state.
        player_id: The player building.
        building_type: Type of building to construct.
        location: Where to build.

    Returns:
        Updated game with new building.

    Raises:
        NotPlayerTurnError: If it's not the player's turn.
        InvalidActionError: If location is invalid.
        InsufficientResourcesError: If player can't afford it.
    """
    is_initial_phase = game.phase == GamePhase.INITIAL_BUILDING

    # Verify it's the player's turn
    if is_initial_phase:
        current_id = get_current_player_id_for_initial_building(game)
        if current_id != player_id:
            raise NotPlayerTurnError("It's not your turn")
    else:
        if game.current_player is None or game.current_player.id != player_id:
            raise NotPlayerTurnError("It's not your turn")

    player = game.get_player_by_id(player_id)
    if player is None:
        raise InvalidActionError("Player not found")

    # Validate location based on building type
    if building_type == BuildingType.BOHIO:
        if not isinstance(location, VertexCoordinate):
            raise InvalidActionError("Bohío must be placed on a vertex")
        valid, error = is_valid_bohio_location(
            location, game.buildings, player_id, is_initial_phase
        )
        if not valid:
            raise InvalidActionError(error)

    elif building_type == BuildingType.STONE_PATH:
        if not isinstance(location, EdgeCoordinate):
            raise InvalidActionError("Stone path must be placed on an edge")
        valid, error = is_valid_stone_path_location(
            location, game.buildings, player_id, is_initial_phase
        )
        if not valid:
            raise InvalidActionError(error)

    elif building_type == BuildingType.TEMPLO:
        if not isinstance(location, VertexCoordinate):
            raise InvalidActionError("Templo must be placed on a vertex")
        valid, error = is_valid_templo_location(location, game.buildings, player_id)
        if not valid:
            raise InvalidActionError(error)

    # Check resources (free during initial building phase)
    if not is_initial_phase:
        if not can_build(player.resources, building_type):
            raise InsufficientResourcesError(
                f"Not enough resources to build {building_type.value}"
            )

    # Create the building
    new_building = Building(
        building_type=building_type,
        location=location,
        player_id=player_id,
    )

    # Update game state
    updated_buildings = game.buildings.copy()

    if building_type == BuildingType.TEMPLO:
        # Remove the Bohío being upgraded
        updated_buildings = [
            b
            for b in updated_buildings
            if not (
                isinstance(b.location, VertexCoordinate)
                and b.location == location
                and b.player_id == player_id
            )
        ]

    updated_buildings.append(new_building)

    # Deduct resources if not initial phase
    updated_players = game.players.copy()
    if not is_initial_phase:
        cost = get_building_cost(building_type)
        player_index = next(i for i, p in enumerate(game.players) if p.id == player_id)
        updated_player = player.model_copy(
            update={"resources": player.resources.subtract_cost(cost)}
        )
        updated_players = [
            updated_player if i == player_index else p
            for i, p in enumerate(game.players)
        ]

    updated_game = game.model_copy(
        update={
            "buildings": updated_buildings,
            "players": updated_players,
        }
    )

    # Update longest path if needed
    updated_game = update_longest_path(updated_game)

    # Check for winner
    updated_game = check_winner(updated_game)

    return updated_game


def trade_with_bank(
    game: Game,
    player_id: uuid.UUID,
    give_resource: ResourceType,
    receive_resource: ResourceType,
) -> Game:
    """Trade resources with the bank at 4:1 ratio.

    Args:
        game: The current game state.
        player_id: The player trading.
        give_resource: Resource to give (4 of these).
        receive_resource: Resource to receive (1 of these).

    Returns:
        Updated game after trade.

    Raises:
        NotPlayerTurnError: If it's not the player's turn.
        InsufficientResourcesError: If player doesn't have enough.
    """
    if game.phase != GamePhase.DEVELOPMENT:
        raise InvalidActionError("Can only trade in development phase")

    if game.current_player is None or game.current_player.id != player_id:
        raise NotPlayerTurnError("It's not your turn")

    player = game.get_player_by_id(player_id)
    if player is None:
        raise InvalidActionError("Player not found")

    if player.resources.get(give_resource) < BANK_TRADE_RATIO:
        raise InsufficientResourcesError(
            f"Need {BANK_TRADE_RATIO} {give_resource.value} to trade"
        )

    # Perform trade
    new_resources = player.resources
    for _ in range(BANK_TRADE_RATIO):
        new_resources = new_resources.subtract(give_resource, 1)
    new_resources = new_resources.add(receive_resource, 1)

    # Update player
    player_index = next(i for i, p in enumerate(game.players) if p.id == player_id)
    updated_player = player.model_copy(update={"resources": new_resources})
    updated_players = [
        updated_player if i == player_index else p for i, p in enumerate(game.players)
    ]

    return game.model_copy(update={"players": updated_players})


def propose_trade(
    game: Game,
    from_player_id: uuid.UUID,
    to_player_id: uuid.UUID,
    offering: Resources,
    requesting: Resources,
) -> Game:
    """Propose a trade to another player.

    Args:
        game: The current game state.
        from_player_id: The player proposing.
        to_player_id: The player receiving the offer.
        offering: Resources being offered.
        requesting: Resources being requested.

    Returns:
        Updated game with pending trade.
    """
    if game.phase != GamePhase.DEVELOPMENT:
        raise InvalidActionError("Can only trade in development phase")

    if game.current_player is None or game.current_player.id != from_player_id:
        raise NotPlayerTurnError("It's not your turn")

    from_player = game.get_player_by_id(from_player_id)
    to_player = game.get_player_by_id(to_player_id)

    if from_player is None or to_player is None:
        raise InvalidActionError("Player not found")

    if not from_player.resources.can_afford(offering):
        raise InsufficientResourcesError("You don't have the resources you're offering")

    trade_offer = TradeOffer(
        from_player_id=from_player_id,
        to_player_id=to_player_id,
        offering=offering,
        requesting=requesting,
    )

    return game.model_copy(update={"pending_trade": trade_offer})


def accept_trade(game: Game, player_id: uuid.UUID) -> Game:
    """Accept a pending trade offer.

    Args:
        game: The current game state.
        player_id: The player accepting (must be the trade target).

    Returns:
        Updated game with trade completed.
    """
    if game.pending_trade is None:
        raise InvalidActionError("No pending trade")

    if game.pending_trade.to_player_id != player_id:
        raise InvalidActionError("This trade is not for you")

    from_player = game.get_player_by_id(game.pending_trade.from_player_id)
    to_player = game.get_player_by_id(player_id)

    if from_player is None or to_player is None:
        raise InvalidActionError("Player not found")

    if not to_player.resources.can_afford(game.pending_trade.requesting):
        raise InsufficientResourcesError("You don't have the requested resources")

    # Execute trade
    from_resources = from_player.resources.subtract_cost(game.pending_trade.offering)
    from_resources = Resources(
        gold=from_resources.gold + game.pending_trade.requesting.gold,
        stone=from_resources.stone + game.pending_trade.requesting.stone,
        cotton=from_resources.cotton + game.pending_trade.requesting.cotton,
        maize=from_resources.maize + game.pending_trade.requesting.maize,
        wood=from_resources.wood + game.pending_trade.requesting.wood,
    )

    to_resources = to_player.resources.subtract_cost(game.pending_trade.requesting)
    to_resources = Resources(
        gold=to_resources.gold + game.pending_trade.offering.gold,
        stone=to_resources.stone + game.pending_trade.offering.stone,
        cotton=to_resources.cotton + game.pending_trade.offering.cotton,
        maize=to_resources.maize + game.pending_trade.offering.maize,
        wood=to_resources.wood + game.pending_trade.offering.wood,
    )

    # Update players
    updated_players = []
    for player in game.players:
        if player.id == from_player.id:
            updated_players.append(
                player.model_copy(update={"resources": from_resources})
            )
        elif player.id == to_player.id:
            updated_players.append(
                player.model_copy(update={"resources": to_resources})
            )
        else:
            updated_players.append(player)

    return game.model_copy(
        update={
            "players": updated_players,
            "pending_trade": None,
        }
    )


def decline_trade(game: Game, player_id: uuid.UUID) -> Game:
    """Decline a pending trade offer."""
    if game.pending_trade is None:
        raise InvalidActionError("No pending trade")

    if game.pending_trade.to_player_id != player_id:
        raise InvalidActionError("This trade is not for you")

    return game.model_copy(update={"pending_trade": None})


def move_conquistador(
    game: Game,
    player_id: uuid.UUID,
    new_location: HexCoordinate,
    steal_from_player_id: uuid.UUID | None = None,
) -> Game:
    """Move the conquistador to a new hex and optionally steal a resource.

    Args:
        game: The current game state.
        player_id: The player moving the conquistador.
        new_location: Where to move the conquistador.
        steal_from_player_id: Optional player to steal from.

    Returns:
        Updated game.
    """
    if game.phase != GamePhase.DEVELOPMENT:
        raise InvalidActionError("Can only move conquistador in development phase")

    if game.current_player is None or game.current_player.id != player_id:
        raise NotPlayerTurnError("It's not your turn")

    # Verify the dice roll was 7
    if game.last_dice_roll is None:
        raise InvalidActionError("Must roll dice first")
    if sum(game.last_dice_roll) != 7:
        raise InvalidActionError("Can only move conquistador when 7 is rolled")

    # Verify location is valid
    hex_exists = any(h.coordinate == new_location for h in game.hexes)
    is_desert = new_location == game.desert_coordinate
    if not hex_exists and not is_desert:
        raise InvalidActionError("Invalid hex location")

    updated_game = game.model_copy(update={"conquistador_coordinate": new_location})

    # Steal from player if specified
    if steal_from_player_id is not None and steal_from_player_id != player_id:
        target_player = updated_game.get_player_by_id(steal_from_player_id)
        stealing_player = updated_game.get_player_by_id(player_id)

        if target_player is None or stealing_player is None:
            raise InvalidActionError("Player not found")

        # Check if target has any resources
        if target_player.resources.total() > 0:
            # Pick a random resource to steal
            available_resources = []
            for resource_type in ResourceType:
                count = target_player.resources.get(resource_type)
                available_resources.extend([resource_type] * count)

            if available_resources:
                stolen_resource = random.choice(available_resources)

                # Update both players
                target_new_resources = target_player.resources.subtract(
                    stolen_resource, 1
                )
                stealing_new_resources = stealing_player.resources.add(
                    stolen_resource, 1
                )

                updated_players = []
                for player in updated_game.players:
                    if player.id == target_player.id:
                        updated_players.append(
                            player.model_copy(
                                update={"resources": target_new_resources}
                            )
                        )
                    elif player.id == stealing_player.id:
                        updated_players.append(
                            player.model_copy(
                                update={"resources": stealing_new_resources}
                            )
                        )
                    else:
                        updated_players.append(player)

                updated_game = updated_game.model_copy(
                    update={"players": updated_players}
                )

    return updated_game


def handle_seven_roll_discards(game: Game) -> dict[uuid.UUID, int]:
    """Calculate how many cards each player must discard on a 7 roll.

    Returns:
        Dict mapping player_id to number of cards to discard.
    """
    discards: dict[uuid.UUID, int] = {}
    for player in game.players:
        count = calculate_discard_count(player.resources.total())
        if count > 0:
            discards[player.id] = count
    return discards


def discard_resources(game: Game, player_id: uuid.UUID, to_discard: Resources) -> Game:
    """Discard resources (when 7 is rolled and player has >7 cards).

    Args:
        game: The current game state.
        player_id: The player discarding.
        to_discard: Resources to discard.

    Returns:
        Updated game.
    """
    player = game.get_player_by_id(player_id)
    if player is None:
        raise InvalidActionError("Player not found")

    required = calculate_discard_count(player.resources.total())
    if to_discard.total() != required:
        raise InvalidActionError(f"Must discard exactly {required} cards")

    if not player.resources.can_afford(to_discard):
        raise InvalidActionError("Cannot discard resources you don't have")

    new_resources = player.resources.subtract_cost(to_discard)

    # Update player
    updated_players = []
    for p in game.players:
        if p.id == player_id:
            updated_players.append(p.model_copy(update={"resources": new_resources}))
        else:
            updated_players.append(p)

    return game.model_copy(update={"players": updated_players})


def buy_development_card(game: Game, player_id: uuid.UUID) -> tuple[Game, CardType]:
    """Buy a development card from the deck.

    Args:
        game: The current game state.
        player_id: The player buying.

    Returns:
        Tuple of (updated game, card type purchased).
    """
    if game.phase != GamePhase.DEVELOPMENT:
        raise InvalidActionError("Can only buy cards in development phase")

    if game.current_player is None or game.current_player.id != player_id:
        raise NotPlayerTurnError("It's not your turn")

    if not game.development_card_deck:
        raise InvalidActionError("No cards remaining in deck")

    player = game.get_player_by_id(player_id)
    if player is None:
        raise InvalidActionError("Player not found")

    from .rules import DEVELOPMENT_CARD_COST

    if not player.resources.can_afford(DEVELOPMENT_CARD_COST):
        raise InsufficientResourcesError("Not enough resources to buy a card")

    # Draw card
    new_deck = game.development_card_deck.copy()
    card_type = new_deck.pop(0)

    # Deduct cost and add card to player
    new_resources = player.resources.subtract_cost(DEVELOPMENT_CARD_COST)
    new_cards = player.development_cards.copy()
    new_cards.append(DevelopmentCard(card_type=card_type, played=False))

    # Update player
    player_index = next(i for i, p in enumerate(game.players) if p.id == player_id)
    updated_player = player.model_copy(
        update={"resources": new_resources, "development_cards": new_cards}
    )
    updated_players = [
        updated_player if i == player_index else p for i, p in enumerate(game.players)
    ]

    updated_game = game.model_copy(
        update={
            "players": updated_players,
            "development_card_deck": new_deck,
        }
    )

    # Check for winner (VP cards)
    updated_game = check_winner(updated_game)

    return updated_game, card_type


def play_warrior_card(
    game: Game,
    player_id: uuid.UUID,
    new_location: HexCoordinate,
    steal_from_player_id: uuid.UUID | None = None,
) -> Game:
    """Play a warrior card to move the conquistador.

    Args:
        game: The current game state.
        player_id: The player playing the card.
        new_location: Where to move the conquistador.
        steal_from_player_id: Optional player to steal from.

    Returns:
        Updated game.
    """
    if game.phase != GamePhase.DEVELOPMENT:
        raise InvalidActionError("Can only play cards in development phase")

    if game.current_player is None or game.current_player.id != player_id:
        raise NotPlayerTurnError("It's not your turn")

    player = game.get_player_by_id(player_id)
    if player is None:
        raise InvalidActionError("Player not found")

    # Find an unplayed warrior card
    card_index = None
    for i, card in enumerate(player.development_cards):
        if card.card_type == CardType.GUERRERO_NAOMA and not card.played:
            card_index = i
            break

    if card_index is None:
        raise InvalidActionError("No warrior card available")

    # Mark card as played and increment warrior count
    new_cards = player.development_cards.copy()
    new_cards[card_index] = DevelopmentCard(
        card_type=CardType.GUERRERO_NAOMA, played=True
    )

    player_index = next(i for i, p in enumerate(game.players) if p.id == player_id)
    updated_player = player.model_copy(
        update={
            "development_cards": new_cards,
            "warriors_played": player.warriors_played + 1,
        }
    )
    updated_players = [
        updated_player if i == player_index else p for i, p in enumerate(game.players)
    ]

    updated_game = game.model_copy(update={"players": updated_players})

    # Move conquistador
    updated_game = updated_game.model_copy(
        update={"conquistador_coordinate": new_location}
    )

    # Update largest army
    updated_game = update_largest_army(updated_game)

    # Handle stealing (similar to move_conquistador)
    if steal_from_player_id is not None and steal_from_player_id != player_id:
        target_player = updated_game.get_player_by_id(steal_from_player_id)
        stealing_player = updated_game.get_player_by_id(player_id)

        if target_player and stealing_player and target_player.resources.total() > 0:
            available_resources = []
            for resource_type in ResourceType:
                count = target_player.resources.get(resource_type)
                available_resources.extend([resource_type] * count)

            if available_resources:
                stolen_resource = random.choice(available_resources)
                target_new = target_player.resources.subtract(stolen_resource, 1)
                stealing_new = stealing_player.resources.add(stolen_resource, 1)

                updated_players = []
                for p in updated_game.players:
                    if p.id == target_player.id:
                        updated_players.append(
                            p.model_copy(update={"resources": target_new})
                        )
                    elif p.id == stealing_player.id:
                        updated_players.append(
                            p.model_copy(update={"resources": stealing_new})
                        )
                    else:
                        updated_players.append(p)

                updated_game = updated_game.model_copy(
                    update={"players": updated_players}
                )

    # Check for winner
    updated_game = check_winner(updated_game)

    return updated_game


def end_turn(game: Game, player_id: uuid.UUID) -> Game:
    """End the current player's turn.

    Args:
        game: The current game state.
        player_id: The player ending their turn.

    Returns:
        Updated game with next player active.
    """
    if game.phase not in (GamePhase.DEVELOPMENT, GamePhase.INITIAL_BUILDING):
        raise InvalidActionError("Cannot end turn in current phase")

    if game.phase == GamePhase.INITIAL_BUILDING:
        current_id = get_current_player_id_for_initial_building(game)
        if current_id != player_id:
            raise NotPlayerTurnError("It's not your turn")
        return advance_initial_building(game)

    if game.current_player is None or game.current_player.id != player_id:
        raise NotPlayerTurnError("It's not your turn")

    # Move to next player (current_player_index is not None since current_player exists)
    assert game.current_player_index is not None
    next_index = (game.current_player_index + 1) % len(game.players)

    return game.model_copy(
        update={
            "current_player_index": next_index,
            "last_dice_roll": None,
            "pending_trade": None,
        }
    )


def update_longest_path(game: Game) -> Game:
    """Update which player has the longest path bonus."""
    longest_length = 0
    longest_player_id: uuid.UUID | None = None

    for player in game.players:
        length = find_longest_path_length(game.buildings, player.id)
        if length >= MINIMUM_PATH_LENGTH and length > longest_length:
            longest_length = length
            longest_player_id = player.id

    # Only change if someone new has longest, or current holder drops below
    if longest_player_id != game.longest_path_player_id:
        return game.model_copy(update={"longest_path_player_id": longest_player_id})

    return game


def update_largest_army(game: Game) -> Game:
    """Update which player has the largest army bonus."""
    largest_count = 0
    largest_player_id: uuid.UUID | None = None

    for player in game.players:
        if (
            player.warriors_played >= MINIMUM_ARMY_SIZE
            and player.warriors_played > largest_count
        ):
            largest_count = player.warriors_played
            largest_player_id = player.id

    if largest_player_id != game.largest_army_player_id:
        return game.model_copy(update={"largest_army_player_id": largest_player_id})

    return game


def check_winner(game: Game) -> Game:
    """Check if any player has won the game."""
    if game.phase != GamePhase.DEVELOPMENT:
        return game

    for player in game.players:
        has_longest = game.longest_path_player_id == player.id
        has_largest = game.largest_army_player_id == player.id
        vp = player.victory_points(game.buildings, has_longest, has_largest)

        if vp >= VICTORY_POINTS_TO_WIN:
            return game.model_copy(
                update={
                    "phase": GamePhase.ENDED,
                    "winner_id": player.id,
                }
            )

    return game


def increment_viewers(game: Game) -> Game:
    """Increment the viewer count."""
    return game.model_copy(update={"viewers_count": game.viewers_count + 1})


def decrement_viewers(game: Game) -> Game:
    """Decrement the viewer count."""
    new_count = max(0, game.viewers_count - 1)
    return game.model_copy(update={"viewers_count": new_count})
