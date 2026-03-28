from asyncio import gather
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

import database
from auth import CurrentUser
from models.customer import Customer
from models.user import User                # ensures users table is created
from routers import auth as auth_router
from schemas import (
    CustomerSchema,
    PaginatedCustomersResponse,
    SingleCustomerResponse,
    IngestResponse,
    HealthResponse,
    ErrorResponse,
)
from services.ingestion import fetch_all_customers, upsert_customers


# ── Lifespan: create ALL tables on startup ────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Creates customers + users tables if they don't exist."""
    async with database.engine.begin() as conn:
        await conn.run_sync(database.Base.metadata.create_all)
    yield


app = FastAPI(
    title="Customer Pipeline Service",
    version="4.0.0",
    lifespan=lifespan,
)

# ── Routers ───────────────────────────────────────────────────────────────────
app.include_router(auth_router.router)


# ── Health (public) ───────────────────────────────────────────────────────────
@app.get("/api/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    return HealthResponse(status="healthy", service="pipeline-service")


# ── Ingest (🔒 protected) ─────────────────────────────────────────────────────
@app.post(
    "/api/ingest",
    response_model=IngestResponse,
    responses={
        401: {"model": ErrorResponse, "description": "Not authenticated"},
        502: {"model": ErrorResponse, "description": "Flask unreachable"},
        500: {"model": ErrorResponse, "description": "Database error"},
    },
)
async def ingest(
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(database.get_db)],
) -> IngestResponse:
    """
    🔒 Protected: requires Bearer token.
    Fetches all pages from Flask concurrently, upserts into PostgreSQL.
    """
    try:
        customers = await fetch_all_customers()
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Failed to fetch from mock-server: {e}")

    try:
        count = await upsert_customers(db, customers)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {e}")

    return IngestResponse(status="success", records_processed=count)


# ── Customers List (🔒 protected) ─────────────────────────────────────────────
@app.get(
    "/api/customers",
    response_model=PaginatedCustomersResponse,
    responses={
        401: {"model": ErrorResponse, "description": "Not authenticated"},
        400: {"model": ErrorResponse, "description": "Invalid pagination params"},
    },
)
async def get_customers(
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(database.get_db)],
    page: int = 1,
    limit: int = 10,
) -> PaginatedCustomersResponse:
    """🔒 Protected: requires Bearer token."""
    if page < 1 or limit < 1:
        raise HTTPException(
            status_code=400,
            detail="page and limit must be positive integers"
        )

    # Both DB queries fire concurrently
    total_result, rows_result = await gather(
        db.execute(select(func.count(Customer.customer_id))),
        db.execute(
            select(Customer)
            .order_by(Customer.created_at.desc())   # stable pagination order
            .offset((page - 1) * limit)
            .limit(limit)
        ),
    )

    total = total_result.scalar() or 0
    rows  = rows_result.scalars().all()

    return PaginatedCustomersResponse(
        data=[CustomerSchema.model_validate(c) for c in rows],
        total=total,
        page=page,
        limit=limit,
    )


# ── Single Customer (🔒 protected) ────────────────────────────────────────────
@app.get(
    "/api/customers/{customer_id}",
    response_model=SingleCustomerResponse,
    responses={
        401: {"model": ErrorResponse, "description": "Not authenticated"},
        404: {"model": ErrorResponse, "description": "Customer not found"},
    },
)
async def get_customer(
    customer_id: str,
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(database.get_db)],
) -> SingleCustomerResponse:
    """🔒 Protected: requires Bearer token."""
    result = await db.execute(
        select(Customer).where(Customer.customer_id == customer_id)
    )
    c = result.scalar_one_or_none()

    if not c:
        raise HTTPException(status_code=404, detail=f"Customer '{customer_id}' not found")

    return SingleCustomerResponse(data=CustomerSchema.model_validate(c))
