from datetime import date, datetime
from decimal import Decimal
from typing import Optional, List

from pydantic import BaseModel, EmailStr, field_validator, ConfigDict


# ── Customer Schema ────────────────────────────────────────────────────────────

class CustomerSchema(BaseModel):
    """
    Pydantic model for a single customer record.
    Used for both response serialization and data validation.

    ConfigDict(from_attributes=True) tells Pydantic to read values
    from SQLAlchemy ORM object attributes (not just plain dicts).
    """
    model_config = ConfigDict(from_attributes=True)

    customer_id:     str
    first_name:      str
    last_name:       str
    email:           EmailStr          # validates email format automatically
    phone:           Optional[str]  = None
    address:         Optional[str]  = None
    date_of_birth:   Optional[date] = None
    account_balance: Optional[Decimal] = None
    created_at:      Optional[datetime] = None

    @field_validator("customer_id")
    @classmethod
    def customer_id_must_not_be_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("customer_id cannot be blank")
        return v

    @field_validator("first_name", "last_name")
    @classmethod
    def names_must_not_be_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Name fields cannot be blank")
        return v.strip()

    @field_validator("account_balance")
    @classmethod
    def balance_must_not_be_negative(cls, v: Optional[Decimal]) -> Optional[Decimal]:
        if v is not None and v < 0:
            raise ValueError("account_balance cannot be negative")
        return v


# ── Paginated Response ─────────────────────────────────────────────────────────

class PaginatedCustomersResponse(BaseModel):
    """Wraps a list of customers with pagination metadata."""
    data:  List[CustomerSchema]
    total: int
    page:  int
    limit: int


# ── Single Customer Response ───────────────────────────────────────────────────

class SingleCustomerResponse(BaseModel):
    """Wraps a single customer."""
    data: CustomerSchema


# ── Ingest Response ────────────────────────────────────────────────────────────

class IngestResponse(BaseModel):
    """Returned after a successful ingestion run."""
    status:            str
    records_processed: int


# ── Health Response ────────────────────────────────────────────────────────────

class HealthResponse(BaseModel):
    status:  str
    service: str


# ── Error Response ─────────────────────────────────────────────────────────────

class ErrorResponse(BaseModel):
    detail: str


# ── Auth Schemas ───────────────────────────────────────────────────────────────

class UserCreate(BaseModel):
    """Request body for POST /api/auth/register"""
    username: str
    email:    EmailStr
    password: str

    @field_validator("username")
    @classmethod
    def username_min_length(cls, v: str) -> str:
        if len(v.strip()) < 3:
            raise ValueError("username must be at least 3 characters")
        return v.strip()

    @field_validator("password")
    @classmethod
    def password_min_length(cls, v: str) -> str:
        if len(v) < 6:
            raise ValueError("password must be at least 6 characters")
        return v


class UserResponse(BaseModel):
    """Returned after register — never exposes password_hash"""
    model_config = ConfigDict(from_attributes=True)

    id:       int
    username: str
    email:    EmailStr


class Token(BaseModel):
    """Returned after successful login"""
    access_token: str
    token_type:   str = "bearer"
