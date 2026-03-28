import asyncio
import math
from datetime import datetime, date, UTC
from decimal import Decimal

import aiohttp
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from models.customer import Customer

FLASK_BASE_URL = "http://mock-server:5000"


async def fetch_page(session: aiohttp.ClientSession, page: int, limit: int) -> dict:
    """Fetch a single page from Flask asynchronously."""
    async with session.get(
        f"{FLASK_BASE_URL}/api/customers",
        params={"page": page, "limit": limit},
    ) as response:
        response.raise_for_status()
        return await response.json()


async def fetch_all_customers() -> list[dict]:
    """
    Fetch ALL customers from Flask by:
    1. Getting page 1 to find the total count
    2. Firing ALL remaining page requests concurrently with asyncio.gather()
    """
    limit = 10

    async with aiohttp.ClientSession() as session:
        # Step 1: fetch first page to learn total count
        first = await fetch_page(session, 1, limit)
        total = first.get("total", 0)
        all_customers = list(first.get("data", []))

        # Step 2: fire all remaining pages concurrently
        total_pages = math.ceil(total / limit)
        if total_pages > 1:
            tasks = [fetch_page(session, p, limit) for p in range(2, total_pages + 1)]
            results = await asyncio.gather(*tasks)
            for result in results:
                all_customers.extend(result.get("data", []))

    return all_customers


def _parse_customer(raw: dict) -> Customer:
    """Convert a raw dict from Flask into a Customer ORM object."""
    dob = None
    if raw.get("date_of_birth"):
        dob = date.fromisoformat(raw["date_of_birth"])

    created = None
    if raw.get("created_at"):
        created = datetime.fromisoformat(raw["created_at"].replace("Z", "+00:00"))

    balance = None
    if raw.get("account_balance") is not None:
        balance = Decimal(str(raw["account_balance"]))

    return Customer(
        customer_id=raw["customer_id"],
        first_name=raw["first_name"],
        last_name=raw["last_name"],
        email=raw["email"],
        phone=raw.get("phone"),
        address=raw.get("address"),
        date_of_birth=dob,
        account_balance=balance,
        created_at=created,
    )


async def upsert_customers(db: AsyncSession, customers: list[dict]) -> int:
    """
    True bulk upsert using PostgreSQL INSERT ... ON CONFLICT DO UPDATE.
    Much faster than row-by-row merge() — sends ONE statement to the DB.
    """
    if not customers:
        return 0

    # Parse all rows and strip SQLAlchemy internal state
    parsed_data = [_parse_customer(raw).__dict__ for raw in customers]
    for d in parsed_data:
        d.pop("_sa_instance_state", None)

    stmt = insert(Customer).values(parsed_data)

    # If customer_id already exists → update all other fields
    update_stmt = stmt.on_conflict_do_update(
        index_elements=["customer_id"],
        set_={
            "first_name":      stmt.excluded.first_name,
            "last_name":       stmt.excluded.last_name,
            "email":           stmt.excluded.email,
            "account_balance": stmt.excluded.account_balance,
            "date_of_birth":   stmt.excluded.date_of_birth,
            "phone":           stmt.excluded.phone,
            "address":         stmt.excluded.address,
        }
    )

    await db.execute(update_stmt)
    await db.commit()
    return len(customers)
