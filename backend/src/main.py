import contextlib
import logging
from collections.abc import AsyncIterator
from typing import TypedDict

import fastapi
from fastapi import status
from fastapi.middleware.cors import CORSMiddleware

from . import dependencies, settings
from .routes import game, websocket


def create_app(settings_: settings.Settings) -> fastapi.FastAPI:
    @contextlib.asynccontextmanager
    async def lifespan(app: fastapi.FastAPI) -> AsyncIterator[None]:
        # Add any piece of configuration require to run the system.
        # Ideally, we should include all configuration here and avoid the
        # use of global variables, but sometimes the third party libraries
        # don't really help, so we need to make exceptions.

        yield
        # Release any potential resource that was acquired while setting
        # the above configuration, like deleting temporary files or closing
        # db connections.

    app = fastapi.FastAPI(
        title="Teyuna - The Lost City",
        description="A multiplayer strategy board game celebrating the Tayrona civilization",
        version="0.1.0",
        lifespan=lifespan,
    )

    # Configure CORS for frontend access
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],  # In production, restrict to specific origins
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    loglevel = logging.getLevelNamesMapping()[settings_.loglevel]
    print(f"Setting log level to: {settings_.loglevel} ({loglevel})")
    logging.basicConfig(level=loglevel)

    app.include_router(game.router)
    app.include_router(websocket.router)

    return app


app = create_app(dependencies.settings())


class _HealthResponse(TypedDict):
    message: str


@app.get(
    "/health",
    status_code=status.HTTP_200_OK,
    response_description="Health check",
)
def health_check() -> _HealthResponse:
    # NOTE: here we should implement all necessary validations,
    # like checking the database connection, the cache connection, etc.
    return {"message": "OK"}
