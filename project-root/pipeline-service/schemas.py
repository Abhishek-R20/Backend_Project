from datetime import date, datetime
from decimal import Decimal
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field


# ── Customer Schemas ──────────────────────────────────────────────────────────

class CustomerBase(BaseModel):
    """Core data and validation using Field() instead of validators."""
    customer_id: str = Field(min_length=1, description="Unique ID cannot be blank")
    first_name: str = Field(min_length=1, max_length=50)
    last_name: str = Field(min_length=1, max_length=50)
    email: EmailStr
    phone: Optional[str] = Field(default=None)
    address: Optional[str] = Field(default=None)
    date_of_birth: Optional[date] = None
    account_balance: Optional[Decimal] = Field(default=None, ge=0)


class CustomerSchema(CustomerBase):
    """Used for reading data from the DB."""
    model_config = ConfigDict(from_attributes=True)
    created_at: Optional[datetime] = None


# ── Auth & User Schemas ───────────────────────────────────────────────────────

class UserBase(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    email: EmailStr = Field(max_length=120)


class UserCreate(UserBase):
    """Request body for registration."""
    password: str = Field(min_length=6)


class UserResponse(UserBase):
    """Standard public response — no sensitive data."""
    model_config = ConfigDict(from_attributes=True)
    id: int


class Token(BaseModel):
    """JWT Token structure."""
    access_token: str
    token_type: str = "bearer"


# ── Response Wrappers ─────────────────────────────────────────────────────────

class PaginatedCustomersResponse(BaseModel):
    data: List[CustomerSchema]
    total: int
    page: int
    limit: int


class SingleCustomerResponse(BaseModel):
    data: CustomerSchema


class IngestResponse(BaseModel):
    status: str
    records_processed: int


class HealthResponse(BaseModel):
    status: str
    service: str


class ErrorResponse(BaseModel):
    detail: str
