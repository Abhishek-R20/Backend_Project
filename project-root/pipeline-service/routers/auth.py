from datetime import timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

import database
from auth import (
    ACCESS_TOKEN_EXPIRE_MINUTES,
    CurrentUser,
    create_access_token,
    hash_password,
    verify_password,
)
from models.user import User
from schemas import Token, UserCreate, UserResponse

router = APIRouter(prefix="/api/auth", tags=["Auth"])


# ── Register ──────────────────────────────────────────────────────────────────

@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
async def register(
    user: UserCreate,
    db: Annotated[AsyncSession, Depends(database.get_db)],
):
    """
    Register a new user.
    - Checks username uniqueness (case-insensitive) — same as your users.py
    - Checks email uniqueness (case-insensitive)
    - Hashes password with bcrypt before storing
    """
    # Check username uniqueness (case-insensitive) — matches your pattern
    existing = await db.execute(
        select(User).where(func.lower(User.username) == user.username.lower())
    )
    if existing.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already exists",
        )

    # Check email uniqueness (case-insensitive) — matches your pattern
    existing_email = await db.execute(
        select(User).where(func.lower(User.email) == user.email.lower())
    )
    if existing_email.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already exists",
        )

    new_user = User(
        username=user.username,
        email=user.email.lower(),          # store email lowercase — matches your pattern
        password_hash=hash_password(user.password),
    )
    db.add(new_user)         # no await — just adds to session memory
    await db.commit()        # await — actual DB write
    await db.refresh(new_user)  # await — reload to get generated id

    return new_user


# ── Login ─────────────────────────────────────────────────────────────────────

@router.post("/token", response_model=Token)
async def login(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    db: Annotated[AsyncSession, Depends(database.get_db)],
):
    """
    Login with username + password → returns JWT Bearer token.
    OAuth2PasswordRequestForm sends 'username' field — we treat it as username.
    Uses same pattern as your login_for_access_token in users.py.
    """
    result = await db.execute(
        select(User).where(func.lower(User.username) == form_data.username.lower())
    )
    user = result.scalar_one_or_none()

    # Don't reveal which field failed — security best practice (your comment)
    if not user or not verify_password(form_data.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token = create_access_token(
        data={"sub": user.username},   # 'sub' = standard JWT subject claim
        expires_delta=timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES),
    )

    return Token(access_token=access_token, token_type="bearer")


# ── Me ────────────────────────────────────────────────────────────────────────

@router.get("/me", response_model=UserResponse)
async def get_me(current_user: CurrentUser):
    """
    Returns currently authenticated user.
    Exact same pattern as your: @router.get("/me") + CurrentUser dependency.
    No DB call needed — user object already loaded by CurrentUser dependency.
    """
    return current_user
