from __future__ import annotations

from datetime import UTC, datetime, date
from decimal import Decimal

from sqlalchemy import DateTime, Date, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from database import Base

class Customer(Base):
    __tablename__ = "customers"

    customer_id: Mapped[str] = mapped_column(String(50), primary_key=True, index=True)

    first_name: Mapped[str] = mapped_column(String(100), nullable=False)
    last_name: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)

    phone: Mapped[str | None] = mapped_column(String(20), nullable=True)
    address: Mapped[str | None] = mapped_column(Text, nullable=True)

    date_of_birth: Mapped[date | None] = mapped_column(Date, nullable=True)

    account_balance: Mapped[Decimal | None] = mapped_column(
        Numeric(precision=15, scale=2),
        nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC)
    )

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}"

    def __repr__(self) -> str:
        return f"<Customer(id='{self.customer_id}', email='{self.email}')>"
