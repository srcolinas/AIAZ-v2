"""JWT authentication for Teyuna game."""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from pydantic import BaseModel

from . import dependencies

# Security scheme for Swagger UI
security = HTTPBearer(auto_error=False)


class TokenPayload(BaseModel):
    """JWT token payload."""

    player_id: uuid.UUID
    game_id: uuid.UUID
    username: str
    exp: datetime


class TokenData(BaseModel):
    """Extracted token data after validation."""

    player_id: uuid.UUID
    game_id: uuid.UUID
    username: str


def create_player_token(
    player_id: uuid.UUID,
    game_id: uuid.UUID,
    username: str,
) -> str:
    """Create a JWT token for a player.

    Args:
        player_id: The player's UUID.
        game_id: The game's UUID.
        username: The player's username.

    Returns:
        Encoded JWT token string.
    """
    settings = dependencies.settings()

    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.jwt_expire_minutes)

    payload = {
        "player_id": str(player_id),
        "game_id": str(game_id),
        "username": username,
        "exp": expire,
    }

    token = jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)
    return token


def decode_token(token: str) -> TokenData:
    """Decode and validate a JWT token.

    Args:
        token: The JWT token string.

    Returns:
        TokenData with player information.

    Raises:
        HTTPException: If token is invalid or expired.
    """
    settings = dependencies.settings()

    try:
        payload = jwt.decode(
            token, settings.jwt_secret, algorithms=[settings.jwt_algorithm]
        )
        player_id = uuid.UUID(payload["player_id"])
        game_id = uuid.UUID(payload["game_id"])
        username = payload["username"]

        return TokenData(player_id=player_id, game_id=game_id, username=username)

    except JWTError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid token: {e}",
            headers={"WWW-Authenticate": "Bearer"},
        ) from e
    except (KeyError, ValueError) as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Malformed token payload: {e}",
            headers={"WWW-Authenticate": "Bearer"},
        ) from e


def get_optional_token(
    credentials: Annotated[
        HTTPAuthorizationCredentials | None, Depends(security)
    ] = None,
) -> TokenData | None:
    """Get token data if provided, None otherwise.

    Use this for endpoints that optionally require authentication.
    """
    if credentials is None:
        return None

    return decode_token(credentials.credentials)


def get_required_token(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(security)],
) -> TokenData:
    """Get token data, raising 401 if not provided.

    Use this for endpoints that require authentication.
    """
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return decode_token(credentials.credentials)


def verify_game_access(token: TokenData, game_id: uuid.UUID) -> None:
    """Verify that a token grants access to a specific game.

    Args:
        token: The decoded token data.
        game_id: The game ID to verify access to.

    Raises:
        HTTPException: If token doesn't grant access to the game.
    """
    if token.game_id != game_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Token does not grant access to this game",
        )
