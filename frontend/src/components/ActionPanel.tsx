import { useState } from "react";
import type { GameState, PlayerResources, ResourceType } from "../types/game";
import { RESOURCE_INFO, BUILDING_COSTS } from "../types/game";
import { useGameState } from "../hooks/useGameState";

interface ActionPanelProps {
  gameState: GameState;
  playerResources: PlayerResources | null;
  isCurrentPlayer: boolean;
  token: string;
}

export function ActionPanel({
  gameState,
  playerResources,
  isCurrentPlayer,
  token,
}: ActionPanelProps) {
  const [showTradeDialog, setShowTradeDialog] = useState(false);
  const { sendMessage } = useGameState(gameState.id, token);

  const canRollDice =
    isCurrentPlayer &&
    gameState.phase === "development" &&
    !gameState.last_dice_roll;

  const canEndTurn =
    isCurrentPlayer &&
    gameState.phase === "development" &&
    gameState.last_dice_roll;

  const handleRollDice = () => {
    sendMessage("roll_dice");
  };

  const handleEndTurn = () => {
    sendMessage("end_turn");
  };

  const handleBuyCard = () => {
    sendMessage("buy_card");
  };

  // Check if player can afford development card
  const canBuyCard =
    isCurrentPlayer &&
    gameState.phase === "development" &&
    playerResources &&
    playerResources.resources.gold >= 1 &&
    playerResources.resources.cotton >= 1 &&
    playerResources.resources.maize >= 1;

  return (
    <div className="bg-white rounded-lg shadow-lg p-4">
      <h3 className="text-lg font-semibold text-sierra-800 mb-4">Actions</h3>

      {!isCurrentPlayer && gameState.phase !== "ended" && (
        <div className="text-sierra-500 text-center py-4">
          Waiting for{" "}
          {
            gameState.players.find(
              (p) => p.id === gameState.current_player_id
            )?.username
          }
          's turn...
        </div>
      )}

      {gameState.phase === "waiting_for_players" && (
        <div className="text-sierra-500 text-center py-4">
          Waiting for more players to join...
        </div>
      )}

      {gameState.phase === "ended" && (
        <div className="text-center py-4">
          <div className="text-2xl mb-2">🎉</div>
          <div className="text-sierra-700 font-semibold">
            {gameState.players.find((p) => p.id === gameState.winner_id)
              ?.username || "Someone"}{" "}
            wins!
          </div>
        </div>
      )}

      {isCurrentPlayer && gameState.phase === "development" && (
        <div className="space-y-3">
          {/* Roll Dice */}
          <button
            onClick={handleRollDice}
            disabled={!canRollDice}
            className="w-full btn-primary disabled:opacity-50 disabled:cursor-not-allowed"
          >
            🎲 Roll Dice
          </button>

          {/* Build buttons */}
          <div className="grid grid-cols-3 gap-2">
            <BuildButton
              label="Road"
              icon="🛤️"
              cost={BUILDING_COSTS.stone_path}
              resources={playerResources?.resources}
              disabled={!canEndTurn}
              onClick={() => {
                /* TODO: Enable build mode */
              }}
            />
            <BuildButton
              label="House"
              icon="🏠"
              cost={BUILDING_COSTS.bohio}
              resources={playerResources?.resources}
              disabled={!canEndTurn}
              onClick={() => {
                /* TODO: Enable build mode */
              }}
            />
            <BuildButton
              label="Temple"
              icon="🏛️"
              cost={BUILDING_COSTS.templo}
              resources={playerResources?.resources}
              disabled={!canEndTurn}
              onClick={() => {
                /* TODO: Enable build mode */
              }}
            />
          </div>

          {/* Trade and Card buttons */}
          <div className="flex gap-2">
            <button
              onClick={() => setShowTradeDialog(true)}
              disabled={!canEndTurn}
              className="flex-1 btn-secondary disabled:opacity-50"
            >
              🔄 Trade
            </button>
            <button
              onClick={handleBuyCard}
              disabled={!canBuyCard}
              className="flex-1 btn-secondary disabled:opacity-50"
              title="Cost: 1 Gold, 1 Cotton, 1 Maize"
            >
              📜 Buy Card
            </button>
          </div>

          {/* End Turn */}
          <button
            onClick={handleEndTurn}
            disabled={!canEndTurn}
            className="w-full bg-terracotta-500 hover:bg-terracotta-600 text-white font-semibold py-2 px-4 rounded-lg transition-colors disabled:opacity-50"
          >
            ✓ End Turn
          </button>
        </div>
      )}

      {isCurrentPlayer && gameState.phase === "initial_building" && (
        <div className="space-y-3">
          <p className="text-sierra-600 text-sm">
            Place your initial settlement and road on the board.
          </p>
          <div className="grid grid-cols-2 gap-2">
            <button className="btn-primary">🏠 Place House</button>
            <button className="btn-primary">🛤️ Place Road</button>
          </div>
          <button
            onClick={handleEndTurn}
            className="w-full btn-secondary"
          >
            ✓ Done
          </button>
        </div>
      )}

      {/* Trade Dialog */}
      {showTradeDialog && (
        <TradeDialog
          playerResources={playerResources}
          onClose={() => setShowTradeDialog(false)}
          sendMessage={sendMessage}
        />
      )}
    </div>
  );
}

interface BuildButtonProps {
  label: string;
  icon: string;
  cost: Record<string, number>;
  resources?: Record<string, number>;
  disabled: boolean;
  onClick: () => void;
}

function BuildButton({
  label,
  icon,
  cost,
  resources,
  disabled,
  onClick,
}: BuildButtonProps) {
  const canAfford =
    resources &&
    Object.entries(cost).every(
      ([resource, amount]) => (resources[resource] || 0) >= amount
    );

  return (
    <button
      onClick={onClick}
      disabled={disabled || !canAfford}
      className="flex flex-col items-center p-2 bg-sierra-100 hover:bg-sierra-200 rounded-lg transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
      title={Object.entries(cost)
        .filter(([, v]) => v > 0)
        .map(([k, v]) => `${v} ${k}`)
        .join(", ")}
    >
      <span className="text-xl">{icon}</span>
      <span className="text-xs text-sierra-700">{label}</span>
    </button>
  );
}

interface TradeDialogProps {
  playerResources: PlayerResources | null;
  onClose: () => void;
  sendMessage: (type: string, data?: Record<string, unknown>) => void;
}

function TradeDialog({
  playerResources,
  onClose,
  sendMessage,
}: TradeDialogProps) {
  const [giveResource, setGiveResource] = useState<ResourceType>("wood");
  const [receiveResource, setReceiveResource] = useState<ResourceType>("stone");

  const canTrade =
    playerResources &&
    playerResources.resources[giveResource] >= 4 &&
    giveResource !== receiveResource;

  const handleTrade = () => {
    if (canTrade) {
      sendMessage("trade_bank", {
        give: giveResource,
        receive: receiveResource,
      });
      onClose();
    }
  };

  const resourceTypes: ResourceType[] = [
    "gold",
    "stone",
    "cotton",
    "maize",
    "wood",
  ];

  return (
    <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50">
      <div className="bg-white rounded-lg shadow-xl p-6 max-w-sm w-full mx-4">
        <h3 className="text-xl font-semibold text-sierra-800 mb-4">
          Trade with Bank
        </h3>
        <p className="text-sierra-600 text-sm mb-4">
          Trade 4 of one resource for 1 of another
        </p>

        <div className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-sierra-700 mb-1">
              Give (4)
            </label>
            <select
              value={giveResource}
              onChange={(e) => setGiveResource(e.target.value as ResourceType)}
              className="w-full px-3 py-2 border border-sierra-300 rounded-lg focus:border-gold-500 focus:outline-none"
            >
              {resourceTypes.map((type) => (
                <option key={type} value={type}>
                  {RESOURCE_INFO[type].icon} {RESOURCE_INFO[type].name} (
                  {playerResources?.resources[type] || 0})
                </option>
              ))}
            </select>
          </div>

          <div className="text-center text-2xl">↓</div>

          <div>
            <label className="block text-sm font-medium text-sierra-700 mb-1">
              Receive (1)
            </label>
            <select
              value={receiveResource}
              onChange={(e) =>
                setReceiveResource(e.target.value as ResourceType)
              }
              className="w-full px-3 py-2 border border-sierra-300 rounded-lg focus:border-gold-500 focus:outline-none"
            >
              {resourceTypes.map((type) => (
                <option key={type} value={type}>
                  {RESOURCE_INFO[type].icon} {RESOURCE_INFO[type].name}
                </option>
              ))}
            </select>
          </div>
        </div>

        <div className="flex gap-3 mt-6">
          <button onClick={onClose} className="flex-1 btn-secondary">
            Cancel
          </button>
          <button
            onClick={handleTrade}
            disabled={!canTrade}
            className="flex-1 btn-primary disabled:opacity-50"
          >
            Trade
          </button>
        </div>
      </div>
    </div>
  );
}
