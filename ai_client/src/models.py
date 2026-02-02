"""Data models for the AI client."""

from __future__ import annotations

from enum import Enum
from typing import Any

import pydantic


class ResourceType(str, Enum):
    """Types of resources."""

    GOLD = "gold"
    STONE = "stone"
    COTTON = "cotton"
    MAIZE = "maize"
    WOOD = "wood"


class BuildingType(str, Enum):
    """Types of buildings."""

    BOHIO = "bohio"
    TEMPLO = "templo"
    STONE_PATH = "stone_path"


class CardType(str, Enum):
    """Types of development cards."""

    GUERRERO_NAOMA = "guerrero_naoma"
    ABUNDANCIA_DE_LA_TIERRA = "abundancia_de_la_tierra"
    SABIDURIA_DEL_MAMA = "sabiduria_del_mama"
    NUEVOS_CAMINOS = "nuevos_caminos"
    AVANCE_ANCESTRAL = "avance_ancestral"


class GamePhase(str, Enum):
    """Game phases."""

    WAITING_FOR_PLAYERS = "waiting_for_players"
    INITIAL_BUILDING = "initial_building"
    DEVELOPMENT = "development"
    ENDED = "ended"


class HexCoordinate(pydantic.BaseModel):
    """Hex coordinate."""

    q: int
    r: int


class Hex(pydantic.BaseModel):
    """A hex on the board."""

    q: int
    r: int
    hex_type: str
    number_token: int | None


class Location(pydantic.BaseModel):
    """Building location."""

    hex_q: int
    hex_r: int
    direction: int
    is_vertex: bool


class Building(pydantic.BaseModel):
    """A building on the board."""

    type: BuildingType
    player_id: str
    location: Location


class Player(pydantic.BaseModel):
    """A player in the game."""

    id: str
    username: str
    color: str
    victory_points: int
    resource_count: int
    card_count: int


class Resources(pydantic.BaseModel):
    """Resource counts."""

    gold: int = 0
    stone: int = 0
    cotton: int = 0
    maize: int = 0
    wood: int = 0

    def total(self) -> int:
        return self.gold + self.stone + self.cotton + self.maize + self.wood

    def can_afford(self, cost: Resources) -> bool:
        return (
            self.gold >= cost.gold
            and self.stone >= cost.stone
            and self.cotton >= cost.cotton
            and self.maize >= cost.maize
            and self.wood >= cost.wood
        )


class DevelopmentCard(pydantic.BaseModel):
    """A development card."""

    type: CardType
    played: bool


class PlayerResources(pydantic.BaseModel):
    """Player's private resources and cards."""

    resources: Resources
    development_cards: list[DevelopmentCard]


class GameState(pydantic.BaseModel):
    """Complete game state from server."""

    id: str
    phase: GamePhase
    hexes: list[Hex]
    players: list[Player]
    buildings: list[Building]
    desert_location: HexCoordinate | None
    conquistador_location: HexCoordinate | None
    current_player_id: str | None
    longest_path_player_id: str | None
    largest_army_player_id: str | None
    winner_id: str | None
    viewers_count: int
    last_dice_roll: tuple[int, int] | None = None


# Building costs
BUILDING_COSTS: dict[BuildingType, Resources] = {
    BuildingType.BOHIO: Resources(stone=1, wood=1, cotton=1, maize=1),
    BuildingType.TEMPLO: Resources(gold=3, maize=2),
    BuildingType.STONE_PATH: Resources(stone=1, wood=1),
}

DEVELOPMENT_CARD_COST = Resources(gold=1, cotton=1, maize=1)
