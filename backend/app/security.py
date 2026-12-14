"""Authentication, password hashing, JWT tokens, and RBAC dependencies."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Optional

import bcrypt
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from .config import Settings, get_settings
from .schemas import Role, UserPublic

bearer_scheme = HTTPBearer(auto_error=False)


class AppProblemError(Exception):
    """Domain exception formatted as RFC 7807 Problem Details."""

    def __init__(self, status_code: int, title: str, detail: str, error_type: str = "about:blank"):
        self.status_code = status_code
        self.title = title
        self.detail = detail
        self.error_type = error_type
        super().__init__(detail)


def hash_password(plain_password: str) -> str:
    """Hash a plaintext password using bcrypt."""
    salt = bcrypt.gensalt(rounds=10)
    hashed = bcrypt.hashpw(plain_password.encode("utf-8"), salt)
    return hashed.decode("utf-8")


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Verify a plaintext password against a stored bcrypt hash."""
    try:
        return bcrypt.checkpw(plain_password.encode("utf-8"), password_hash.encode("utf-8"))
    except ValueError:
        return False


def create_access_token(user: UserPublic, settings: Optional[Settings] = None) -> str:
    """Create a signed HS256 JWT access token for an authenticated user."""
    cfg = settings or get_settings()
    now = datetime.now(timezone.utc)
    expire = now + timedelta(minutes=cfg.access_token_expire_minutes)
    payload = {
        "sub": str(user.id),
        "email": user.email,
        "name": user.name,
        "role": user.role.value,
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
    }
    return jwt.encode(payload, cfg.jwt_secret_key, algorithm=cfg.jwt_algorithm)


def decode_access_token(token: str, settings: Optional[Settings] = None) -> UserPublic:
    """Decode and validate a JWT access token into a UserPublic claim object."""
    cfg = settings or get_settings()
    try:
        payload = jwt.decode(token, cfg.jwt_secret_key, algorithms=[cfg.jwt_algorithm])
        return UserPublic(
            id=int(payload["sub"]),
            name=str(payload["name"]),
            email=str(payload["email"]),
            role=Role(payload["role"]),
            created_at="",
        )
    except (jwt.PyJWTError, KeyError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
) -> UserPublic:
    """FastAPI dependency enforcing valid bearer authentication (401 on missing/bad token)."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication credentials were not provided",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return decode_access_token(credentials.credentials)


def require_agent(current_user: UserPublic = Depends(get_current_user)) -> UserPublic:
    """FastAPI dependency enforcing support agent role (403 for employees)."""
    if current_user.role != Role.AGENT:
        raise AppProblemError(
            status_code=status.HTTP_403_FORBIDDEN,
            title="Insufficient permissions",
            detail="Support agent role is required for this operation.",
            error_type="https://supportdesk.local/errors/forbidden",
        )
    return current_user
