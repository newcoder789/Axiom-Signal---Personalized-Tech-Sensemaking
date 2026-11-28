"""Backend JWT verification dependency for server-to-server BFF authentication."""
import os
import uuid
from typing import Optional

import jwt
from fastapi import Header, HTTPException

EXPECTED_ISSUER = "axiom-web"
EXPECTED_AUDIENCE = "axiom-api"
MIN_SECRET_LENGTH = 32


def _get_jwt_secret() -> str:
    secret = os.environ.get("BACKEND_JWT_SECRET", "")
    if len(secret) < MIN_SECRET_LENGTH:
        raise HTTPException(
            status_code=500,
            detail="BACKEND_JWT_SECRET is missing or shorter than 32 characters",
        )
    return secret


def verify_backend_token(token: str) -> str:
    """Verify an HS256 BFF JWT and return the canonical UUID string from `sub`."""
    if not token or not isinstance(token, str):
        raise HTTPException(status_code=401, detail="Missing bearer token")

    secret = _get_jwt_secret()

    try:
        payload = jwt.decode(
            token,
            secret,
            algorithms=["HS256"],
            audience=EXPECTED_AUDIENCE,
            issuer=EXPECTED_ISSUER,
            options={"require": ["exp", "iss", "aud", "sub"]},
        )
    except jwt.PyJWTError as exc:
        raise HTTPException(status_code=401, detail="Invalid or expired token") from exc

    sub = payload.get("sub")
    if not sub or not isinstance(sub, str):
        raise HTTPException(status_code=401, detail="Token missing valid sub claim")

    try:
        parsed = uuid.UUID(sub)
    except ValueError as exc:
        raise HTTPException(status_code=401, detail="Token sub must be a UUID") from exc

    return str(parsed)


async def get_current_user(authorization: Optional[str] = Header(default=None)) -> str:
    """FastAPI dependency that authenticates requests via Authorization: Bearer <jwt>."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing or malformed Authorization header")
    token = authorization[len("Bearer "):].strip()
    if not token:
        raise HTTPException(status_code=401, detail="Empty bearer token")
    return verify_backend_token(token)


def assert_matching_user_id(token_user_id: str, supplied: Optional[str]) -> None:
    """Reject with HTTP 400 if a client-supplied user_id/userId disagrees with the token."""
    if supplied is not None and supplied != "" and supplied != token_user_id:
        raise HTTPException(
            status_code=400,
            detail="Supplied user_id does not match authenticated token",
        )
