import asyncio
from datetime import datetime, date
from decimal import Decimal

import aiohttp
from sqlalchemy import select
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
    This is much faster than fetching pages one-by-one.
    """
    limit = 10

    async with aiohttp.ClientSession() as session:
        # Step 1: fetch first page to learn total count
        first = await fetch_page(session, 1, limit)
        total = first.get("total", 0)
        all_customers = list(first.get("data", []))

        # Step 2: calculate how many more pages we need
        import math
        total_pages = math.ceil(total / limit)

        if total_pages > 1:
            # Fire all remaining pages at the same time (concurrent!)
            tasks = [
                fetch_page(session, p, limit)
                for p in range(2, total_pages + 1)
            ]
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
    Async upsert — check each customer_id, update if exists, insert if not.
    Uses async db.merge() which handles both cases in one call.
    """
    count = 0
    for raw in customers:
        obj = _parse_customer(raw)
        await db.merge(obj)   # async merge = INSERT or UPDATE
        count += 1

    await db.commit()
    return count

