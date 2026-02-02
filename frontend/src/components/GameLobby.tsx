import { useState, useEffect } from "react";
import type { GameResponse } from "../types/game";

interface GameLobbyProps {
  onJoinGame: (gameId: string, token: string, playerId: string) => void;
  onViewGame: (gameId: string) => void;
}

export function GameLobby({ onJoinGame, onViewGame }: GameLobbyProps) {
  const [games, setGames] = useState<GameResponse[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [username, setUsername] = useState("");
  const [numPlayers, setNumPlayers] = useState(3);
  const [joiningGameId, setJoiningGameId] = useState<string | null>(null);

  const fetchGames = async () => {
    try {
      const response = await fetch("/api/games");
      if (!response.ok) throw new Error("Failed to fetch games");
      const data = await response.json();
      setGames(data);
      setError(null);
    } catch (e) {
      setError("Failed to load games");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchGames();
    const interval = setInterval(fetchGames, 5000);
    return () => clearInterval(interval);
  }, []);

  const handleCreateGame = async () => {
    try {
      setError(null);
      const response = await fetch("/api/games", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ num_players: numPlayers }),
      });

      if (!response.ok) throw new Error("Failed to create game");

      const game = await response.json();
      setGames((prev) => [...prev, game]);

      // Automatically join the created game if username is provided
      if (username.trim()) {
        setJoiningGameId(game.id);
        await handleJoinGame(game.id);
      }
    } catch (e) {
      setError("Failed to create game");
    }
  };

  const handleJoinGame = async (gameId: string) => {
    if (!username.trim()) {
      setError("Please enter a username");
      return;
    }

    try {
      setError(null);
      const response = await fetch(`/api/games/${gameId}/join`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username: username.trim() }),
      });

      if (!response.ok) {
        const data = await response.json();
        throw new Error(data.detail || "Failed to join game");
      }

      const data = await response.json();
      onJoinGame(gameId, data.token, data.player_id);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to join game");
    } finally {
      setJoiningGameId(null);
    }
  };

  const getPhaseLabel = (phase: string) => {
    switch (phase) {
      case "waiting_for_players":
        return "Waiting for Players";
      case "initial_building":
        return "Building Phase";
      case "development":
        return "In Progress";
      case "ended":
        return "Finished";
      default:
        return phase;
    }
  };

  const getPhaseClass = (phase: string) => {
    switch (phase) {
      case "waiting_for_players":
        return "phase-waiting";
      case "initial_building":
        return "phase-building";
      case "development":
        return "phase-development";
      case "ended":
        return "phase-ended";
      default:
        return "";
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-b from-sierra-800 to-sierra-900 p-8">
      <div className="max-w-4xl mx-auto">
        <header className="text-center mb-12">
          <h1 className="text-5xl font-display font-bold text-gold-400 mb-4">
            Teyuna
          </h1>
          <p className="text-xl text-sierra-300">The Lost City</p>
          <p className="text-sierra-400 mt-2">
            A multiplayer strategy board game celebrating the Tayrona
            civilization
          </p>
        </header>

        {error && (
          <div className="bg-terracotta-100 border border-terracotta-400 text-terracotta-700 px-4 py-3 rounded mb-6">
            {error}
          </div>
        )}

        {/* Create Game Section */}
        <div className="bg-sierra-700 rounded-lg p-6 mb-8 shadow-xl">
          <h2 className="text-2xl font-semibold text-gold-400 mb-4">
            Create New Game
          </h2>

          <div className="flex flex-wrap gap-4 items-end">
            <div className="flex-1 min-w-48">
              <label className="block text-sierra-300 mb-2">Your Name</label>
              <input
                type="text"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                placeholder="Enter your name"
                className="w-full px-4 py-2 rounded bg-sierra-600 text-white placeholder-sierra-400 border border-sierra-500 focus:border-gold-400 focus:outline-none"
              />
            </div>

            <div className="w-32">
              <label className="block text-sierra-300 mb-2">Players</label>
              <select
                value={numPlayers}
                onChange={(e) => setNumPlayers(Number(e.target.value))}
                className="w-full px-4 py-2 rounded bg-sierra-600 text-white border border-sierra-500 focus:border-gold-400 focus:outline-none"
              >
                <option value={3}>3 Players</option>
                <option value={4}>4 Players</option>
              </select>
            </div>

            <button onClick={handleCreateGame} className="btn-primary">
              Create Game
            </button>
          </div>
        </div>

        {/* Games List */}
        <div className="bg-sierra-700 rounded-lg p-6 shadow-xl">
          <h2 className="text-2xl font-semibold text-gold-400 mb-4">
            Available Games
          </h2>

          {loading ? (
            <div className="text-sierra-400 text-center py-8">
              Loading games...
            </div>
          ) : games.length === 0 ? (
            <div className="text-sierra-400 text-center py-8">
              No games available. Create one to get started!
            </div>
          ) : (
            <div className="space-y-4">
              {games.map((game) => (
                <div
                  key={game.id}
                  className="bg-sierra-600 rounded-lg p-4 flex flex-wrap gap-4 items-center justify-between"
                >
                  <div className="flex-1 min-w-48">
                    <div className="flex items-center gap-3">
                      <span className={`phase-indicator ${getPhaseClass(game.phase)}`}>
                        {getPhaseLabel(game.phase)}
                      </span>
                      <span className="text-sierra-300">
                        {game.players.length}/{game.max_players} players
                      </span>
                    </div>
                    <div className="text-sierra-400 text-sm mt-1">
                      {game.players.map((p) => p.username).join(", ") ||
                        "No players yet"}
                    </div>
                  </div>

                  <div className="flex gap-2">
                    {game.phase === "waiting_for_players" &&
                      game.players.length < game.max_players && (
                        <button
                          onClick={() => handleJoinGame(game.id)}
                          disabled={
                            joiningGameId === game.id || !username.trim()
                          }
                          className="btn-primary disabled:opacity-50"
                        >
                          {joiningGameId === game.id ? "Joining..." : "Join"}
                        </button>
                      )}
                    <button
                      onClick={() => onViewGame(game.id)}
                      className="btn-secondary"
                    >
                      Watch
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Footer */}
        <footer className="text-center mt-12 text-sierra-500">
          <p>
            Inspired by the ancient Tayrona civilization of Colombia's Sierra
            Nevada
          </p>
        </footer>
      </div>
    </div>
  );
}
