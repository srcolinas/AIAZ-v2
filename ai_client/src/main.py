"""Main entry point for the Teyuna AI Client."""

import asyncio
import logging
import signal
import sys

from .agent import TeyunaAgent
from .settings import Settings

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


async def main() -> None:
    """Run the AI client."""
    settings = Settings()

    logger.info(f"Starting Teyuna AI Client")
    logger.info(f"Server: {settings.server_url}")
    logger.info(f"Player name: {settings.player_name}")
    logger.info(f"Model: {settings.model_provider}/{settings.model_name}")

    agent = TeyunaAgent(settings)

    # Handle shutdown gracefully
    def shutdown_handler(sig: int, frame: object) -> None:
        logger.info("Shutting down...")
        agent.stop()

    signal.signal(signal.SIGINT, shutdown_handler)
    signal.signal(signal.SIGTERM, shutdown_handler)

    try:
        await agent.run(settings.game_id)
    except KeyboardInterrupt:
        logger.info("Interrupted by user")
    except Exception as e:
        logger.error(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
