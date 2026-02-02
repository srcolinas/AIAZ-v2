import { useMemo } from "react";
import type {
  GameState,
  PlayerResources,
  Hex,
  Building,
  HexCoordinate,
} from "../types/game";
import { HEX_INFO } from "../types/game";
import {
  hexToPixel,
  hexPolygonPoints,
  getBoardBounds,
  HEX_SIZE,
  vertexPosition,
  edgePosition,
} from "../utils/hexUtils";
import { PlayerHand } from "./PlayerHand";
import { ActionPanel } from "./ActionPanel";
import { GameInfo } from "./GameInfo";

interface GameBoardProps {
  gameState: GameState;
  playerResources: PlayerResources | null;
  playerId: string | null;
  token: string | null;
  isViewer: boolean;
}

export function GameBoard({
  gameState,
  playerResources,
  playerId,
  token,
  isViewer,
}: GameBoardProps) {
  const { hexes, buildings, conquistador_location, desert_location, players } =
    gameState;

  // Calculate board bounds for SVG viewBox
  const bounds = useMemo(() => {
    const hexCoords = hexes.map((h) => ({ q: h.q, r: h.r }));
    return getBoardBounds(hexCoords, HEX_SIZE);
  }, [hexes]);

  const padding = HEX_SIZE;
  const width = bounds.maxX - bounds.minX + padding * 2;
  const height = bounds.maxY - bounds.minY + padding * 2;

  // Offset to center the board
  const offsetX = -bounds.minX + padding;
  const offsetY = -bounds.minY + padding;

  const isCurrentPlayer = playerId === gameState.current_player_id;
  const currentPlayer = players.find((p) => p.id === playerId);

  return (
    <div className="flex flex-col lg:flex-row gap-6">
      {/* Main game board */}
      <div className="flex-1">
        <div className="bg-white rounded-lg shadow-xl p-4">
          <svg
            viewBox={`0 0 ${width} ${height}`}
            className="w-full h-auto max-h-[70vh]"
            style={{ minHeight: "400px" }}
          >
            <g transform={`translate(${offsetX}, ${offsetY})`}>
              {/* Render hexes */}
              {hexes.map((hex) => (
                <HexTile
                  key={`hex-${hex.q}-${hex.r}`}
                  hex={hex}
                  isBlocked={
                    conquistador_location?.q === hex.q &&
                    conquistador_location?.r === hex.r
                  }
                />
              ))}

              {/* Render buildings */}
              {buildings.map((building, idx) => (
                <BuildingMarker
                  key={`building-${idx}`}
                  building={building}
                  players={players}
                />
              ))}

              {/* Render conquistador */}
              {conquistador_location && (
                <ConquistadorMarker location={conquistador_location} />
              )}
            </g>
          </svg>
        </div>

        {/* Dice display */}
        {gameState.last_dice_roll && (
          <div className="mt-4 flex justify-center gap-4">
            <DiceDisplay value={gameState.last_dice_roll[0]} />
            <DiceDisplay value={gameState.last_dice_roll[1]} />
            <span className="flex items-center text-2xl font-bold text-sierra-700">
              = {gameState.last_dice_roll[0] + gameState.last_dice_roll[1]}
            </span>
          </div>
        )}
      </div>

      {/* Sidebar */}
      <div className="w-full lg:w-80 space-y-4">
        {/* Game info */}
        <GameInfo gameState={gameState} playerId={playerId} />

        {/* Player hand (if playing) */}
        {!isViewer && playerResources && currentPlayer && (
          <PlayerHand
            resources={playerResources.resources}
            cards={playerResources.development_cards}
            playerColor={currentPlayer.color}
          />
        )}

        {/* Action panel (if playing) */}
        {!isViewer && token && (
          <ActionPanel
            gameState={gameState}
            playerResources={playerResources}
            isCurrentPlayer={isCurrentPlayer}
            token={token}
          />
        )}
      </div>
    </div>
  );
}

// Hex tile component
function HexTile({ hex, isBlocked }: { hex: Hex; isBlocked: boolean }) {
  const center = hexToPixel(hex.q, hex.r, HEX_SIZE);
  const points = hexPolygonPoints(center.x, center.y, HEX_SIZE - 2);
  const hexInfo = HEX_INFO[hex.hex_type];

  return (
    <g className="hex">
      <polygon
        points={points}
        fill={hexInfo.color}
        stroke="#333"
        strokeWidth={2}
        opacity={isBlocked ? 0.5 : 1}
      />
      {/* Hex icon/type indicator */}
      <text
        x={center.x}
        y={center.y - 10}
        textAnchor="middle"
        fontSize={20}
        dominantBaseline="middle"
      >
        {hexInfo.icon}
      </text>
      {/* Number token */}
      {hex.number_token && (
        <g>
          <circle cx={center.x} cy={center.y + 12} r={14} fill="white" />
          <text
            x={center.x}
            y={center.y + 12}
            textAnchor="middle"
            dominantBaseline="middle"
            fontSize={14}
            fontWeight={hex.number_token === 6 || hex.number_token === 8 ? "bold" : "normal"}
            fill={hex.number_token === 6 || hex.number_token === 8 ? "#dc2626" : "#333"}
          >
            {hex.number_token}
          </text>
        </g>
      )}
    </g>
  );
}

// Building marker component
function BuildingMarker({
  building,
  players,
}: {
  building: Building;
  players: GameState["players"];
}) {
  const player = players.find((p) => p.id === building.player_id);
  const color = player?.color || "#666";

  if (building.location.is_vertex) {
    // Settlement or city at vertex
    const pos = vertexPosition(
      building.location.hex_q,
      building.location.hex_r,
      building.location.direction,
      HEX_SIZE
    );

    if (building.type === "bohio") {
      // House shape for Bohío
      return (
        <g transform={`translate(${pos.x}, ${pos.y})`}>
          <polygon
            points="-8,6 0,-8 8,6"
            fill={color}
            stroke="#333"
            strokeWidth={1}
          />
          <rect x={-6} y={0} width={12} height={8} fill={color} stroke="#333" strokeWidth={1} />
        </g>
      );
    } else if (building.type === "templo") {
      // Temple shape for Templo
      return (
        <g transform={`translate(${pos.x}, ${pos.y})`}>
          <polygon
            points="-10,8 0,-12 10,8"
            fill={color}
            stroke="#333"
            strokeWidth={1}
          />
          <rect x={-8} y={0} width={16} height={10} fill={color} stroke="#333" strokeWidth={1} />
          <rect x={-4} y={3} width={8} height={7} fill="#fff" stroke="#333" strokeWidth={0.5} />
        </g>
      );
    }
  } else {
    // Road at edge
    const pos = edgePosition(
      building.location.hex_q,
      building.location.hex_r,
      building.location.direction,
      HEX_SIZE
    );

    return (
      <rect
        x={pos.x - 12}
        y={pos.y - 3}
        width={24}
        height={6}
        fill={color}
        stroke="#333"
        strokeWidth={1}
        rx={2}
        transform={`rotate(${building.location.direction * 60}, ${pos.x}, ${pos.y})`}
      />
    );
  }

  return null;
}

// Conquistador marker
function ConquistadorMarker({ location }: { location: HexCoordinate }) {
  const center = hexToPixel(location.q, location.r, HEX_SIZE);

  return (
    <g transform={`translate(${center.x}, ${center.y})`}>
      <circle r={18} fill="#1e293b" opacity={0.8} />
      <text
        textAnchor="middle"
        dominantBaseline="middle"
        fontSize={24}
        fill="#fff"
      >
        ⚔️
      </text>
    </g>
  );
}

// Dice display component
function DiceDisplay({ value }: { value: number }) {
  const dots: Record<number, [number, number][]> = {
    1: [[0, 0]],
    2: [
      [-1, -1],
      [1, 1],
    ],
    3: [
      [-1, -1],
      [0, 0],
      [1, 1],
    ],
    4: [
      [-1, -1],
      [1, -1],
      [-1, 1],
      [1, 1],
    ],
    5: [
      [-1, -1],
      [1, -1],
      [0, 0],
      [-1, 1],
      [1, 1],
    ],
    6: [
      [-1, -1],
      [1, -1],
      [-1, 0],
      [1, 0],
      [-1, 1],
      [1, 1],
    ],
  };

  return (
    <div className="w-12 h-12 bg-white rounded-lg shadow-md flex items-center justify-center border-2 border-sierra-300">
      <svg width={32} height={32} viewBox="-2 -2 4 4">
        {dots[value]?.map(([x, y], i) => (
          <circle
            key={i}
            cx={x * 0.7}
            cy={y * 0.7}
            r={0.35}
            fill="#1e293b"
          />
        ))}
      </svg>
    </div>
  );
}
