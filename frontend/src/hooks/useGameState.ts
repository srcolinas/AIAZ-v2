import { useState, useEffect, useCallback, useRef } from "react";
import type {
  GameState,
  PlayerResources,
  WebSocketMessage,
  MessageType,
} from "../types/game";

interface UseGameStateReturn {
  gameState: GameState | null;
  playerResources: PlayerResources | null;
  connected: boolean;
  error: string | null;
  sendMessage: (type: MessageType, data?: Record<string, unknown>) => void;
}

export function useGameState(
  gameId: string | null,
  token: string | null
): UseGameStateReturn {
  const [gameState, setGameState] = useState<GameState | null>(null);
  const [playerResources, setPlayerResources] =
    useState<PlayerResources | null>(null);
  const [connected, setConnected] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const wsRef = useRef<WebSocket | null>(null);

  const sendMessage = useCallback(
    (type: MessageType, data: Record<string, unknown> = {}) => {
      if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
        wsRef.current.send(JSON.stringify({ type, data }));
      }
    },
    []
  );

  useEffect(() => {
    if (!gameId) {
      setGameState(null);
      setPlayerResources(null);
      setConnected(false);
      return;
    }

    const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
    const host = window.location.host;
    const wsUrl = token
      ? `${protocol}//${host}/games/${gameId}/ws?token=${token}`
      : `${protocol}//${host}/games/${gameId}/ws`;

    const ws = new WebSocket(wsUrl);
    wsRef.current = ws;

    ws.onopen = () => {
      setConnected(true);
      setError(null);
    };

    ws.onclose = () => {
      setConnected(false);
    };

    ws.onerror = () => {
      setError("WebSocket connection error");
      setConnected(false);
    };

    ws.onmessage = (event) => {
      try {
        const message: WebSocketMessage = JSON.parse(event.data);
        handleMessage(message);
      } catch (e) {
        console.error("Failed to parse WebSocket message:", e);
      }
    };

    const handleMessage = (message: WebSocketMessage) => {
      switch (message.type) {
        case "game_state":
          setGameState(message.data as unknown as GameState);
          break;

        case "player_resources":
          setPlayerResources(message.data as unknown as PlayerResources);
          break;

        case "error":
          setError((message.data as { message: string }).message);
          break;

        case "viewer_count_changed":
          setGameState((prev) =>
            prev
              ? {
                  ...prev,
                  viewers_count: (message.data as { count: number }).count,
                }
              : null
          );
          break;

        case "dice_rolled":
          const diceData = message.data as {
            die1: number;
            die2: number;
          };
          setGameState((prev) =>
            prev
              ? {
                  ...prev,
                  last_dice_roll: [diceData.die1, diceData.die2],
                }
              : null
          );
          break;

        case "turn_changed":
          const turnData = message.data as {
            current_player_id: string | null;
            phase: string;
          };
          setGameState((prev) =>
            prev
              ? {
                  ...prev,
                  current_player_id: turnData.current_player_id,
                  phase: turnData.phase as GameState["phase"],
                }
              : null
          );
          break;

        case "game_ended":
          const endData = message.data as { winner_id: string };
          setGameState((prev) =>
            prev
              ? {
                  ...prev,
                  phase: "ended",
                  winner_id: endData.winner_id,
                }
              : null
          );
          break;

        default:
          // For other message types, we'll receive a full game_state update
          console.log("Unhandled message type:", message.type);
      }
    };

    return () => {
      ws.close();
      wsRef.current = null;
    };
  }, [gameId, token]);

  return {
    gameState,
    playerResources,
    connected,
    error,
    sendMessage,
  };
}
