import type { GameState } from "../types/game";

interface GameInfoProps {
  gameState: GameState;
  playerId: string | null;
}

export function GameInfo({ gameState, playerId }: GameInfoProps) {
  const { players, phase, viewers_count, longest_path_player_id, largest_army_player_id } =
    gameState;

  const getPhaseLabel = (phase: string) => {
    switch (phase) {
      case "waiting_for_players":
        return "Waiting for Players";
      case "initial_building":
        return "Building Phase";
      case "development":
        return "Development";
      case "ended":
        return "Game Over";
      default:
        return phase;
    }
  };

  const getPhaseClass = (phase: string) => {
    switch (phase) {
      case "waiting_for_players":
        return "bg-sierra-200 text-sierra-700";
      case "initial_building":
        return "bg-jungle-200 text-jungle-700";
      case "development":
        return "bg-gold-200 text-gold-700";
      case "ended":
        return "bg-terracotta-200 text-terracotta-700";
      default:
        return "bg-sierra-200 text-sierra-700";
    }
  };

  return (
    <div className="bg-white rounded-lg shadow-lg p-4">
      {/* Phase indicator */}
      <div className="flex items-center justify-between mb-4">
        <span
          className={`px-3 py-1 rounded-full text-sm font-medium ${getPhaseClass(phase)}`}
        >
          {getPhaseLabel(phase)}
        </span>
        <span className="text-sierra-500 text-sm">
          👁️ {viewers_count} watching
        </span>
      </div>

      {/* Players */}
      <h3 className="text-sm font-medium text-sierra-600 mb-2">Players</h3>
      <div className="space-y-2">
        {players.map((player) => {
          const isCurrentTurn = player.id === gameState.current_player_id;
          const isYou = player.id === playerId;
          const hasLongestPath = player.id === longest_path_player_id;
          const hasLargestArmy = player.id === largest_army_player_id;

          return (
            <div
              key={player.id}
              className={`flex items-center justify-between p-2 rounded-lg ${
                isCurrentTurn ? "bg-gold-100 border border-gold-300" : "bg-sierra-50"
              }`}
            >
              <div className="flex items-center gap-2">
                <div
                  className="w-4 h-4 rounded-full"
                  style={{ backgroundColor: player.color }}
                />
                <span className="font-medium text-sierra-800">
                  {player.username}
                  {isYou && (
                    <span className="text-sierra-500 text-sm ml-1">(you)</span>
                  )}
                </span>
                {isCurrentTurn && (
                  <span className="text-gold-600 text-sm">▶</span>
                )}
              </div>

              <div className="flex items-center gap-2">
                {/* Badges */}
                {hasLongestPath && (
                  <span className="text-sm" title="Longest Path">
                    🛤️
                  </span>
                )}
                {hasLargestArmy && (
                  <span className="text-sm" title="Largest Army">
                    ⚔️
                  </span>
                )}

                {/* Victory Points */}
                <div className="flex items-center gap-1 bg-sierra-200 px-2 py-1 rounded">
                  <span className="text-sm">🏆</span>
                  <span className="font-bold text-sierra-700">
                    {player.victory_points}
                  </span>
                </div>

                {/* Card counts */}
                <div className="flex items-center gap-1 text-sierra-500 text-sm">
                  <span>🃏 {player.resource_count}</span>
                  <span>📜 {player.card_count}</span>
                </div>
              </div>
            </div>
          );
        })}
      </div>

      {/* Victory condition */}
      <div className="mt-4 text-center text-sm text-sierra-500">
        First to 10 VP wins!
      </div>
    </div>
  );
}
