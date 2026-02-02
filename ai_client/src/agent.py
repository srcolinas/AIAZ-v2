"""Pydantic AI Agent for playing Teyuna."""

from __future__ import annotations

import asyncio
import logging
from typing import Any

from pydantic_ai import Agent
from pydantic_ai.models.openai import OpenAIModel
from pydantic_ai.models.anthropic import AnthropicModel

from .client import GameClient
from .models import GamePhase, GameState, PlayerResources
from .settings import Settings
from .strategy import (
    evaluate_game_state,
    get_bank_trade_action,
    get_best_building_action,
    get_conquistador_target,
    get_discard_resources,
    should_buy_card,
    should_end_turn,
    should_roll_dice,
)

logger = logging.getLogger(__name__)


class TeyunaAgent:
    """AI Agent for playing Teyuna game."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.client = GameClient(settings)
        self.game_state: GameState | None = None
        self.player_resources: PlayerResources | None = None
        self._running = False

        # Initialize the LLM model based on settings
        if settings.model_provider == "openai":
            model = OpenAIModel(settings.model_name, api_key=settings.openai_api_key)
        else:
            model = AnthropicModel(
                settings.model_name, api_key=settings.anthropic_api_key
            )

        # Create the Pydantic AI agent
        self.agent = Agent(
            model,
            system_prompt=self._get_system_prompt(),
        )

    def _get_system_prompt(self) -> str:
        """Get the system prompt for the AI agent."""
        return """You are an AI player for Teyuna, a strategy board game similar to Settlers of Catan.

Your goal is to be the first player to reach 10 Victory Points by:
- Building Bohíos (houses) for 1 VP each
- Upgrading to Templos (temples) for 2 VP each
- Having the Longest Path (5+ roads) for 2 VP
- Having the Largest Army (3+ warrior cards) for 2 VP
- Collecting Victory Point cards

Key strategies:
1. Prioritize settlements on hexes with good numbers (6, 8 are best, then 5, 9)
2. Diversify your resource income - don't rely on just one resource
3. Build roads to expand and claim good settlement spots
4. Use the conquistador strategically to block opponents
5. Trade with the bank when you have surplus resources
6. Buy development cards when you can afford them

Be strategic but also consider the current game state and your available resources."""

    async def on_game_state(self, state: GameState) -> None:
        """Handle game state updates."""
        self.game_state = state
        logger.debug(f"Game state updated: phase={state.phase}")

    async def on_player_resources(self, resources: PlayerResources) -> None:
        """Handle player resources updates."""
        self.player_resources = resources
        logger.debug(f"Resources updated: {resources.resources}")

    async def on_error(self, error: str) -> None:
        """Handle errors from the server."""
        logger.error(f"Server error: {error}")

    async def think_and_act(self) -> None:
        """Analyze the game state and take an action."""
        if not self.game_state or not self.player_resources:
            return

        player_id = self.client.player_id
        if not player_id:
            return

        # Check if it's our turn
        if self.game_state.current_player_id != player_id:
            return

        # Add thinking delay
        await asyncio.sleep(self.settings.think_time_ms / 1000)

        try:
            await self._take_action()
        except Exception as e:
            logger.error(f"Error taking action: {e}")

    async def _take_action(self) -> None:
        """Take the best action based on current game state."""
        if not self.game_state or not self.player_resources or not self.client.player_id:
            return

        player_id = self.client.player_id
        game_state = self.game_state
        resources = self.player_resources

        # Evaluate current position
        scores = evaluate_game_state(game_state, player_id, resources)
        logger.info(f"Position scores: {scores}")

        # Handle different game phases
        if game_state.phase == GamePhase.INITIAL_BUILDING:
            await self._handle_initial_building()
        elif game_state.phase == GamePhase.DEVELOPMENT:
            await self._handle_development_phase()

    async def _handle_initial_building(self) -> None:
        """Handle actions during initial building phase."""
        if not self.game_state or not self.client.player_id:
            return

        # In initial building phase, we need to place settlement + road
        # For simplicity, use strategy module to find locations
        from .strategy import find_settlement_location, find_road_location

        settlement_loc = find_settlement_location(self.game_state, self.client.player_id)
        if settlement_loc:
            logger.info(f"Placing initial settlement at {settlement_loc}")
            await self.client.build(
                "bohio",
                settlement_loc[0],
                settlement_loc[1],
                settlement_loc[2],
                is_vertex=True,
            )
            await asyncio.sleep(0.5)

        road_loc = find_road_location(self.game_state, self.client.player_id)
        if road_loc:
            logger.info(f"Placing initial road at {road_loc}")
            await self.client.build(
                "stone_path",
                road_loc[0],
                road_loc[1],
                road_loc[2],
                is_vertex=False,
            )
            await asyncio.sleep(0.5)

        # End turn
        await self.client.end_turn()

    async def _handle_development_phase(self) -> None:
        """Handle actions during development phase."""
        if not self.game_state or not self.player_resources or not self.client.player_id:
            return

        player_id = self.client.player_id
        game_state = self.game_state
        resources = self.player_resources

        # Step 1: Roll dice if needed
        if should_roll_dice(game_state, player_id):
            logger.info("Rolling dice")
            await self.client.roll_dice()
            await asyncio.sleep(0.5)
            return  # Wait for dice result

        # Step 2: Handle conquistador (if we rolled 7)
        if game_state.last_dice_roll and sum(game_state.last_dice_roll) == 7:
            target = get_conquistador_target(game_state, player_id)
            logger.info(f"Moving conquistador to {target[:2]}")
            await self.client.move_conquistador(target[0], target[1], target[2])
            await asyncio.sleep(0.5)

        # Step 3: Try to build
        build_action = get_best_building_action(game_state, player_id, resources)
        if build_action:
            building_type, hex_q, hex_r, direction = build_action
            logger.info(f"Building {building_type} at ({hex_q}, {hex_r}, {direction})")
            await self.client.build(
                building_type.value,
                hex_q,
                hex_r,
                direction,
                is_vertex=(building_type != "stone_path"),
            )
            await asyncio.sleep(0.5)
            return  # Take one action at a time

        # Step 4: Try to trade with bank
        trade_action = get_bank_trade_action(resources)
        if trade_action:
            give, receive = trade_action
            logger.info(f"Trading {give} for {receive} with bank")
            await self.client.trade_bank(give.value, receive.value)
            await asyncio.sleep(0.5)
            return

        # Step 5: Try to buy development card
        if should_buy_card(resources):
            logger.info("Buying development card")
            await self.client.buy_card()
            await asyncio.sleep(0.5)
            return

        # Step 6: End turn
        if should_end_turn(game_state, player_id):
            logger.info("Ending turn")
            await self.client.end_turn()

    async def run(self, game_id: str | None = None) -> None:
        """Run the AI agent.

        Args:
            game_id: Specific game to join, or None to find/create one.
        """
        self._running = True

        try:
            # Find or create a game
            if game_id:
                await self.client.join_game(game_id, self.settings.player_name)
            else:
                # Look for available games
                games = await self.client.list_games()
                available = [
                    g
                    for g in games
                    if g["phase"] == "waiting_for_players"
                    and len(g["players"]) < g["max_players"]
                ]

                if available:
                    game_id = available[0]["id"]
                    await self.client.join_game(game_id, self.settings.player_name)
                else:
                    # Create a new game
                    game_data = await self.client.create_game(3)
                    game_id = game_data["id"]
                    await self.client.join_game(game_id, self.settings.player_name)

            logger.info(f"Joined game {game_id} as {self.settings.player_name}")

            # Connect WebSocket
            await self.client.connect_websocket()

            # Start receiving messages and acting
            receive_task = asyncio.create_task(
                self.client.receive_messages(
                    on_game_state=lambda s: asyncio.create_task(self.on_game_state(s)),
                    on_player_resources=lambda r: asyncio.create_task(
                        self.on_player_resources(r)
                    ),
                    on_error=lambda e: asyncio.create_task(self.on_error(e)),
                )
            )

            # Game loop
            while self._running:
                await self.think_and_act()
                await asyncio.sleep(0.1)

                # Check if game ended
                if self.game_state and self.game_state.phase == GamePhase.ENDED:
                    winner = next(
                        (
                            p
                            for p in self.game_state.players
                            if p.id == self.game_state.winner_id
                        ),
                        None,
                    )
                    if winner:
                        logger.info(f"Game ended! Winner: {winner.username}")
                    self._running = False

            receive_task.cancel()

        finally:
            await self.client.close()

    def stop(self) -> None:
        """Stop the agent."""
        self._running = False
