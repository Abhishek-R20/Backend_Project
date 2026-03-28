import os
from datetime import datetime, timedelta, UTC
from typing import Annotated, Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer

import jwt
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from pwdlib import PasswordHash
from pwdlib.hashers.bcrypt import BcryptHasher

import database
from models.user import User

# ── Password Hashing ──────────────────────────────────────────────────────────
# Explicitly use bcrypt (requires: pwdlib[bcrypt] in requirements.txt)
pwd_context = PasswordHash((BcryptHasher(),))

# ── OAuth2 Scheme ─────────────────────────────────────────────────────────────
# Tells FastAPI: "look for Bearer token in Authorization header"
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/token")

# ── JWT Settings — read from .env via environment ─────────────────────────────
SECRET_KEY = os.getenv("SECRET_KEY", "fallback-dev-key-change-in-production")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))


# ── Helpers ───────────────────────────────────────────────────────────────────

def hash_password(plain: str) -> str:
    """Hash a plain-text password using bcrypt."""
    return pwd_context.hash(plain)


def verify_password(plain: str, hashed: str) -> bool:
    """Compare a plain-text password against its bcrypt hash."""
    return pwd_context.verify(plain, hashed)


def create_access_token(data: dict, expires_delta: timedelta | None = None) -> str:
    """
    Create a signed JWT token.
    'sub' = username, 'exp' = expiry timestamp.
    """
    payload = data.copy()
    delta = expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    expire = datetime.now(UTC) + delta
    payload.update({"exp": expire})
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def verify_access_token(token: str) -> Optional[str]:
    """
    Decode and validate a JWT token.
    Returns the 'sub' claim (username) if valid, None if invalid/expired.
    """
    try:
        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM],
            options={"require": ["exp", "sub"]},
        )
    except jwt.InvalidTokenError:
        return None
    else:
        return payload.get("sub")


# ── CurrentUser Dependency ────────────────────────────────────────────────────

async def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
    db: Annotated[AsyncSession, Depends(database.get_db)],
) -> User:
    """
    FastAPI dependency — extracts + validates JWT, returns the User object.
    Usage: current_user: CurrentUser in any protected endpoint.
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired token",
        headers={"WWW-Authenticate": "Bearer"},
    )

    username = verify_access_token(token)
    if username is None:
        raise credentials_exception

    result = await db.execute(select(User).where(User.username == username))
    user = result.scalar_one_or_none()

    if user is None:
        raise credentials_exception

    return user


# Annotated type alias — clean usage in endpoint signatures
CurrentUser = Annotated[User, Depends(get_current_user)]
