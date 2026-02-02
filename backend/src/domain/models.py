"""Domain models for Teyuna - The Lost City game."""

from __future__ import annotations

import uuid
from enum import Enum
from typing import Annotated

import pydantic


class HexType(str, Enum):
    """Types of hex tiles on the board."""

    SIERRA = "sierra"  # Mountains - produces Gold
    CANTERAS = "canteras"  # Quarries - produces Stone
    TIERRAS_ALTAS = "tierras_altas"  # Highlands - produces Cotton
    VALLES = "valles"  # Valleys - produces Maize
    SELVA = "selva"  # Jungle - produces Wood
    DESERT = "desert"  # Desert - produces nothing


class ResourceType(str, Enum):
    """Types of resources players can collect."""

    GOLD = "gold"  # Oro - from Sierra
    STONE = "stone"  # Piedra - from Canteras
    COTTON = "cotton"  # Algodón - from Tierras Altas
    MAIZE = "maize"  # Maíz - from Valles
    WOOD = "wood"  # Madera - from Selva


# Mapping from hex type to resource type
HEX_TO_RESOURCE: dict[HexType, ResourceType | None] = {
    HexType.SIERRA: ResourceType.GOLD,
    HexType.CANTERAS: ResourceType.STONE,
    HexType.TIERRAS_ALTAS: ResourceType.COTTON,
    HexType.VALLES: ResourceType.MAIZE,
    HexType.SELVA: ResourceType.WOOD,
    HexType.DESERT: None,
}


class BuildingType(str, Enum):
    """Types of buildings players can construct."""

    BOHIO = "bohio"  # Traditional house - 1 VP
    TEMPLO = "templo"  # Temple - 2 VP (upgrade from Bohio)
    STONE_PATH = "stone_path"  # Road - 0 VP


class CardType(str, Enum):
    """Types of development/wisdom cards."""

    GUERRERO_NAOMA = "guerrero_naoma"  # Warrior - move conquistador
    ABUNDANCIA_DE_LA_TIERRA = "abundancia_de_la_tierra"  # Take 2 resources
    SABIDURIA_DEL_MAMA = "sabiduria_del_mama"  # Monopoly on a resource
    NUEVOS_CAMINOS = "nuevos_caminos"  # Build 2 free roads
    AVANCE_ANCESTRAL = "avance_ancestral"  # Victory point card


class GamePhase(str, Enum):
    """Phases of the game."""

    WAITING_FOR_PLAYERS = "waiting_for_players"
    INITIAL_BUILDING = "initial_building"
    DEVELOPMENT = "development"
    ENDED = "ended"


class HexCoordinate(pydantic.BaseModel):
    """Axial coordinate for hex grid positioning.

    Uses the axial coordinate system (q, r) which is standard for hex grids.
    See: https://www.redblobgames.com/grids/hexagons/
    """

    q: int  # Column
    r: int  # Row

    model_config = pydantic.ConfigDict(frozen=True)

    def __hash__(self) -> int:
        return hash((self.q, self.r))

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, HexCoordinate):
            return False
        return self.q == other.q and self.r == other.r


class VertexCoordinate(pydantic.BaseModel):
    """Coordinate for a vertex (corner) of a hex.

    A vertex is identified by its adjacent hex and a direction (0-5).
    Direction 0 is the top vertex, going clockwise.
    """

    hex_coord: HexCoordinate
    direction: Annotated[int, pydantic.Field(ge=0, le=5)]

    model_config = pydantic.ConfigDict(frozen=True)

    def __hash__(self) -> int:
        return hash((self.hex_coord.q, self.hex_coord.r, self.direction))

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, VertexCoordinate):
            return False
        return self.hex_coord == other.hex_coord and self.direction == other.direction


class EdgeCoordinate(pydantic.BaseModel):
    """Coordinate for an edge (side) of a hex.

    An edge is identified by its adjacent hex and a direction (0-5).
    Direction 0 is the top-right edge, going clockwise.
    """

    hex_coord: HexCoordinate
    direction: Annotated[int, pydantic.Field(ge=0, le=5)]

    model_config = pydantic.ConfigDict(frozen=True)

    def __hash__(self) -> int:
        return hash((self.hex_coord.q, self.hex_coord.r, self.direction))

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, EdgeCoordinate):
            return False
        return self.hex_coord == other.hex_coord and self.direction == other.direction


class Hex(pydantic.BaseModel):
    """A hex tile on the game board."""

    coordinate: HexCoordinate
    hex_type: HexType
    number_token: int | None = None  # 2-12, None for desert

    model_config = pydantic.ConfigDict(frozen=True)

    @property
    def produces_resource(self) -> ResourceType | None:
        """Get the resource this hex produces."""
        return HEX_TO_RESOURCE.get(self.hex_type)


class Building(pydantic.BaseModel):
    """A building placed on the board."""

    building_type: BuildingType
    location: VertexCoordinate | EdgeCoordinate
    player_id: uuid.UUID

    model_config = pydantic.ConfigDict(frozen=True)


class DevelopmentCard(pydantic.BaseModel):
    """A development/wisdom card."""

    card_type: CardType
    played: bool = False

    model_config = pydantic.ConfigDict(frozen=True)


class Resources(pydantic.BaseModel):
    """Resource counts for a player."""

    gold: Annotated[int, pydantic.Field(ge=0)] = 0
    stone: Annotated[int, pydantic.Field(ge=0)] = 0
    cotton: Annotated[int, pydantic.Field(ge=0)] = 0
    maize: Annotated[int, pydantic.Field(ge=0)] = 0
    wood: Annotated[int, pydantic.Field(ge=0)] = 0

    def total(self) -> int:
        """Get total number of resource cards."""
        return self.gold + self.stone + self.cotton + self.maize + self.wood

    def get(self, resource_type: ResourceType) -> int:
        """Get count for a specific resource type."""
        return getattr(self, resource_type.value)

    def add(self, resource_type: ResourceType, amount: int = 1) -> Resources:
        """Return new Resources with added resource."""
        return Resources(
            gold=self.gold + (amount if resource_type == ResourceType.GOLD else 0),
            stone=self.stone + (amount if resource_type == ResourceType.STONE else 0),
            cotton=self.cotton
            + (amount if resource_type == ResourceType.COTTON else 0),
            maize=self.maize + (amount if resource_type == ResourceType.MAIZE else 0),
            wood=self.wood + (amount if resource_type == ResourceType.WOOD else 0),
        )

    def subtract(self, resource_type: ResourceType, amount: int = 1) -> Resources:
        """Return new Resources with subtracted resource."""
        current = self.get(resource_type)
        if current < amount:
            raise ValueError(
                f"Cannot subtract {amount} {resource_type.value}, only have {current}"
            )
        return Resources(
            gold=self.gold - (amount if resource_type == ResourceType.GOLD else 0),
            stone=self.stone - (amount if resource_type == ResourceType.STONE else 0),
            cotton=self.cotton
            - (amount if resource_type == ResourceType.COTTON else 0),
            maize=self.maize - (amount if resource_type == ResourceType.MAIZE else 0),
            wood=self.wood - (amount if resource_type == ResourceType.WOOD else 0),
        )

    def can_afford(self, cost: Resources) -> bool:
        """Check if these resources can afford a cost."""
        return (
            self.gold >= cost.gold
            and self.stone >= cost.stone
            and self.cotton >= cost.cotton
            and self.maize >= cost.maize
            and self.wood >= cost.wood
        )

    def subtract_cost(self, cost: Resources) -> Resources:
        """Return new Resources with cost subtracted."""
        if not self.can_afford(cost):
            raise ValueError("Cannot afford cost")
        return Resources(
            gold=self.gold - cost.gold,
            stone=self.stone - cost.stone,
            cotton=self.cotton - cost.cotton,
            maize=self.maize - cost.maize,
            wood=self.wood - cost.wood,
        )


class Player(pydantic.BaseModel):
    """A player in the game."""

    id: uuid.UUID
    username: str
    color: str  # Player color for display
    resources: Resources = pydantic.Field(default_factory=Resources)
    development_cards: list[DevelopmentCard] = pydantic.Field(default_factory=list)
    warriors_played: Annotated[int, pydantic.Field(ge=0)] = 0

    def victory_points(
        self, buildings: list[Building], has_longest_path: bool, has_largest_army: bool
    ) -> int:
        """Calculate victory points for this player."""
        points = 0

        # Points from buildings
        for building in buildings:
            if building.player_id == self.id:
                if building.building_type == BuildingType.BOHIO:
                    points += 1
                elif building.building_type == BuildingType.TEMPLO:
                    points += 2

        # Points from longest path
        if has_longest_path:
            points += 2

        # Points from largest army
        if has_largest_army:
            points += 2

        # Points from victory point cards
        for card in self.development_cards:
            if card.card_type == CardType.AVANCE_ANCESTRAL:
                points += 1

        return points


class TradeOffer(pydantic.BaseModel):
    """A trade offer between players."""

    from_player_id: uuid.UUID
    to_player_id: uuid.UUID | None = None  # None means bank trade
    offering: Resources
    requesting: Resources


class Game(pydantic.BaseModel):
    """Complete game state."""

    id: uuid.UUID
    max_players: Annotated[int, pydantic.Field(ge=3, le=4)]
    phase: GamePhase = GamePhase.WAITING_FOR_PLAYERS
    hexes: list[Hex] = pydantic.Field(default_factory=list)
    desert_coordinate: HexCoordinate | None = None
    conquistador_coordinate: HexCoordinate | None = None
    players: list[Player] = pydantic.Field(default_factory=list)
    buildings: list[Building] = pydantic.Field(default_factory=list)
    development_card_deck: list[CardType] = pydantic.Field(default_factory=list)
    current_player_index: int | None = None
    last_dice_roll: tuple[int, int] | None = None
    pending_trade: TradeOffer | None = None
    longest_path_player_id: uuid.UUID | None = None
    largest_army_player_id: uuid.UUID | None = None
    winner_id: uuid.UUID | None = None
    viewers_count: Annotated[int, pydantic.Field(ge=0)] = 0
    # For initial building phase: track placement order
    initial_building_turns: list[uuid.UUID] = pydantic.Field(default_factory=list)
    initial_building_index: int = 0

    @property
    def current_player(self) -> Player | None:
        """Get the current active player."""
        if self.current_player_index is None:
            return None
        if self.current_player_index >= len(self.players):
            return None
        return self.players[self.current_player_index]

    def get_player_by_id(self, player_id: uuid.UUID) -> Player | None:
        """Get a player by their ID."""
        for player in self.players:
            if player.id == player_id:
                return player
        return None

    def get_buildings_for_player(self, player_id: uuid.UUID) -> list[Building]:
        """Get all buildings owned by a player."""
        return [b for b in self.buildings if b.player_id == player_id]

    def get_hexes_for_number(self, number: int) -> list[Hex]:
        """Get all hexes with a specific number token."""
        return [h for h in self.hexes if h.number_token == number]
