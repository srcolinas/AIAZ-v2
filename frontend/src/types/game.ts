/**
 * Game type definitions for Teyuna frontend.
 */

export type HexType =
  | "sierra"
  | "canteras"
  | "tierras_altas"
  | "valles"
  | "selva"
  | "desert";

export type ResourceType = "gold" | "stone" | "cotton" | "maize" | "wood";

export type BuildingType = "bohio" | "templo" | "stone_path";

export type CardType =
  | "guerrero_naoma"
  | "abundancia_de_la_tierra"
  | "sabiduria_del_mama"
  | "nuevos_caminos"
  | "avance_ancestral";

export type GamePhase =
  | "waiting_for_players"
  | "initial_building"
  | "development"
  | "ended";

export interface HexCoordinate {
  q: number;
  r: number;
}

export interface Hex {
  q: number;
  r: number;
  hex_type: HexType;
  number_token: number | null;
}

export interface Location {
  hex_q: number;
  hex_r: number;
  direction: number;
  is_vertex: boolean;
}

export interface Building {
  type: BuildingType;
  player_id: string;
  location: Location;
}

export interface Player {
  id: string;
  username: string;
  color: string;
  victory_points: number;
  resource_count: number;
  card_count: number;
}

export interface Resources {
  gold: number;
  stone: number;
  cotton: number;
  maize: number;
  wood: number;
}

export interface DevelopmentCard {
  type: CardType;
  played: boolean;
}

export interface PlayerResources {
  resources: Resources;
  development_cards: DevelopmentCard[];
}

export interface GameState {
  id: string;
  phase: GamePhase;
  hexes: Hex[];
  players: Player[];
  buildings: Building[];
  desert_location: HexCoordinate | null;
  conquistador_location: HexCoordinate | null;
  current_player_id: string | null;
  longest_path_player_id: string | null;
  largest_army_player_id: string | null;
  winner_id: string | null;
  viewers_count: number;
  last_dice_roll: [number, number] | null;
}

// WebSocket message types
export type MessageType =
  | "roll_dice"
  | "build"
  | "trade_bank"
  | "trade_player"
  | "accept_trade"
  | "decline_trade"
  | "move_conquistador"
  | "discard_resources"
  | "end_turn"
  | "buy_card"
  | "play_warrior";

export interface WebSocketMessage {
  type: string;
  data: Record<string, unknown>;
}

// API types
export interface CreateGameRequest {
  num_players: number;
}

export interface JoinGameRequest {
  username: string;
}

export interface JoinGameResponse {
  token: string;
  player_id: string;
  username: string;
}

export interface GameResponse {
  id: string;
  max_players: number;
  phase: GamePhase;
  hexes: Hex[];
  desert_location: HexCoordinate | null;
  conquistador_location: HexCoordinate | null;
  players: Player[];
  current_player_id: string | null;
  longest_path_player_id: string | null;
  largest_army_player_id: string | null;
  winner_id: string | null;
  viewers_count: number;
}

// Resource display info
export const RESOURCE_INFO: Record<
  ResourceType,
  { name: string; icon: string; color: string }
> = {
  gold: { name: "Oro", icon: "🥇", color: "#fbbf24" },
  stone: { name: "Piedra", icon: "🪨", color: "#94a3b8" },
  cotton: { name: "Algodón", icon: "☁️", color: "#f8fafc" },
  maize: { name: "Maíz", icon: "🌽", color: "#fcd34d" },
  wood: { name: "Madera", icon: "🌳", color: "#22c55e" },
};

// Hex type to resource mapping
export const HEX_TO_RESOURCE: Record<HexType, ResourceType | null> = {
  sierra: "gold",
  canteras: "stone",
  tierras_altas: "cotton",
  valles: "maize",
  selva: "wood",
  desert: null,
};

// Hex display info
export const HEX_INFO: Record<
  HexType,
  { name: string; color: string; icon: string }
> = {
  sierra: { name: "Sierra", color: "#fbbf24", icon: "⛰️" },
  canteras: { name: "Canteras", color: "#94a3b8", icon: "🏔️" },
  tierras_altas: { name: "Tierras Altas", color: "#a5b4fc", icon: "🏞️" },
  valles: { name: "Valles", color: "#fcd34d", icon: "🌾" },
  selva: { name: "Selva", color: "#22c55e", icon: "🌴" },
  desert: { name: "Desierto", color: "#d4a574", icon: "🏜️" },
};

// Building costs
export const BUILDING_COSTS: Record<BuildingType, Resources> = {
  bohio: { stone: 1, wood: 1, cotton: 1, maize: 1, gold: 0 },
  templo: { gold: 3, maize: 2, stone: 0, wood: 0, cotton: 0 },
  stone_path: { stone: 1, wood: 1, gold: 0, cotton: 0, maize: 0 },
};
