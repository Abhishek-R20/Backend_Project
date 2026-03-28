from datetime import datetime, timedelta, timezone
from typing import Annotated, Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

import database
from models.user import User

# ── Password Hashing ──────────────────────────────────────────────────────────
# bcrypt is the industry standard — slow by design to resist brute force
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# ── OAuth2 Scheme ─────────────────────────────────────────────────────────────
# Tells FastAPI: "look for Bearer token in Authorization header"
# tokenUrl is the login endpoint that issues the token
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/token")

# ── JWT Settings ──────────────────────────────────────────────────────────────
SECRET_KEY = "your-super-secret-key-change-in-production"   # move to .env in prod
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30


# ── Helpers ───────────────────────────────────────────────────────────────────

def hash_password(plain: str) -> str:
    """Hash a plain-text password using bcrypt."""
    return pwd_context.hash(plain)


def verify_password(plain: str, hashed: str) -> bool:
    """Compare a plain-text password against its bcrypt hash."""
    return pwd_context.verify(plain, hashed)


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """
    Create a signed JWT token.
    - 'sub' key = user's username (standard JWT subject claim)
    - 'exp' key = expiry timestamp (added automatically here)
    """
    payload = data.copy()
    expire = datetime.now(timezone.utc) + (
        expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    payload.update({"exp": expire})
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def verify_access_token(token: str) -> Optional[str]:
    """
    Decode and validate a JWT token.
    Returns the 'sub' claim (username) if valid, None if invalid/expired.
    """
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        return username if username else None
    except JWTError:
        return None


# ── CurrentUser Dependency ────────────────────────────────────────────────────
# Matches your pattern: CurrentUser = Annotated[User, Depends(get_current_user)]

async def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
    db: Annotated[AsyncSession, Depends(database.get_db)],
) -> User:
    """
    FastAPI dependency — extracts + validates JWT, returns the User object.
    Used as: current_user: CurrentUser in any protected endpoint.
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired token",
        headers={"WWW-Authenticate": "Bearer"},
    )

    username = verify_access_token(token)
    if username is None:
        raise credentials_exception

    result = await db.execute(
        select(User).where(User.username == username)
    )
    user = result.scalar_one_or_none()

    if user is None:
        raise credentials_exception

    return user


# This is exactly your pattern — Annotated type alias for clean signatures
CurrentUser = Annotated[User, Depends(get_current_user)]
