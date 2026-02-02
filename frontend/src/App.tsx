import { useState, useEffect } from "react";
import { GameLobby } from "./components/GameLobby";
import { GameBoard } from "./components/GameBoard";
import { useGameState } from "./hooks/useGameState";
import type { GameState } from "./types/game";

function App() {
  const [gameId, setGameId] = useState<string | null>(null);
  const [token, setToken] = useState<string | null>(null);
  const [playerId, setPlayerId] = useState<string | null>(null);
  const [isViewer, setIsViewer] = useState(false);

  const { gameState, playerResources, connected, error } = useGameState(
    gameId,
    token
  );

  const handleJoinGame = (
    newGameId: string,
    newToken: string,
    newPlayerId: string
  ) => {
    setGameId(newGameId);
    setToken(newToken);
    setPlayerId(newPlayerId);
    setIsViewer(false);
  };

  const handleViewGame = (newGameId: string) => {
    setGameId(newGameId);
    setToken(null);
    setPlayerId(null);
    setIsViewer(true);
  };

  const handleLeaveGame = () => {
    setGameId(null);
    setToken(null);
    setPlayerId(null);
    setIsViewer(false);
  };

  if (!gameId) {
    return (
      <GameLobby onJoinGame={handleJoinGame} onViewGame={handleViewGame} />
    );
  }

  return (
    <div className="min-h-screen bg-gradient-to-b from-sierra-100 to-sierra-200">
      <header className="bg-sierra-800 text-white p-4 shadow-lg">
        <div className="container mx-auto flex justify-between items-center">
          <h1 className="text-2xl font-display font-bold text-gold-400">
            Teyuna - The Lost City
          </h1>
          <div className="flex items-center gap-4">
            {connected ? (
              <span className="flex items-center gap-2 text-jungle-400">
                <span className="w-2 h-2 bg-jungle-400 rounded-full animate-pulse" />
                Connected
              </span>
            ) : (
              <span className="flex items-center gap-2 text-terracotta-400">
                <span className="w-2 h-2 bg-terracotta-400 rounded-full" />
                Disconnected
              </span>
            )}
            <button
              onClick={handleLeaveGame}
              className="btn-secondary text-sm"
            >
              Leave Game
            </button>
          </div>
        </div>
      </header>

      <main className="container mx-auto p-4">
        {error && (
          <div className="bg-terracotta-100 border border-terracotta-400 text-terracotta-700 px-4 py-3 rounded mb-4">
            {error}
          </div>
        )}

        {gameState ? (
          <GameBoard
            gameState={gameState}
            playerResources={playerResources}
            playerId={playerId}
            token={token}
            isViewer={isViewer}
          />
        ) : (
          <div className="flex justify-center items-center h-64">
            <div className="text-sierra-500">Loading game...</div>
          </div>
        )}
      </main>
    </div>
  );
}

export default App;
