import asyncio
from datetime import datetime, timedelta, timezone
from uuid import UUID

import pytest
from httpx import AsyncClient
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import async_sessionmaker

from app.db.models import OutboxEvent, Reservation


@pytest.mark.asyncio
async def test_create_product_reserve_confirm(
    client: AsyncClient, session_factory: async_sessionmaker
):
    product_resp = await client.post("/products", json={"name": "Phone", "stock": 5})
    assert product_resp.status_code == 201
    product_id = product_resp.json()["id"]

    reserve_resp = await client.post(
        "/reservations",
        json={"product_id": product_id, "user_id": "user-1"},
    )
    assert reserve_resp.status_code == 201
    reservation_id = reserve_resp.json()["id"]
    assert reserve_resp.json()["status"] == "active"

    product_after = await client.get("/products")
    assert next(p for p in product_after.json() if p["id"] == product_id)["stock"] == 4

    confirm_resp = await client.post(f"/reservations/{reservation_id}/confirm")
    assert confirm_resp.status_code == 200
    assert confirm_resp.json()["status"] == "confirmed"

    async with session_factory() as session:
        result = await session.execute(select(OutboxEvent))
        events = list(result.scalars().all())
    assert len(events) == 1
    assert events[0].event_type == "reservation.confirmed"

    metrics = await client.get("/admin/metrics")
    assert metrics.json()["created"] == 1
    assert metrics.json()["confirmed"] == 1


@pytest.mark.asyncio
async def test_reservation_expiry(client: AsyncClient, session_factory: async_sessionmaker):
    product_resp = await client.post("/products", json={"name": "Tablet", "stock": 2})
    product_id = product_resp.json()["id"]

    reserve_resp = await client.post(
        "/reservations",
        json={"product_id": product_id, "user_id": "user-expire"},
    )
    reservation_id = reserve_resp.json()["id"]

    async with session_factory() as session:
        past = datetime.now(timezone.utc) - timedelta(minutes=10)
        await session.execute(
            update(Reservation)
            .where(Reservation.id == UUID(reservation_id))
            .values(expires_at=past)
        )
        await session.commit()

    sync_resp = await client.post("/admin/sync-expired")
    assert sync_resp.status_code == 200
    assert sync_resp.json()["expired_count"] == 1

    get_resp = await client.get(f"/reservations/{reservation_id}")
    assert get_resp.json()["status"] == "expired"

    products = await client.get("/products")
    assert next(p for p in products.json() if p["id"] == product_id)["stock"] == 2

    metrics = await client.get("/admin/metrics")
    assert metrics.json()["expired"] == 1


@pytest.mark.asyncio
async def test_cancel_reservation(client: AsyncClient):
    product_resp = await client.post("/products", json={"name": "Laptop", "stock": 3})
    product_id = product_resp.json()["id"]

    reserve_resp = await client.post(
        "/reservations",
        json={"product_id": product_id, "user_id": "user-cancel"},
    )
    reservation_id = reserve_resp.json()["id"]

    cancel_resp = await client.post(f"/reservations/{reservation_id}/cancel")
    assert cancel_resp.status_code == 200
    assert cancel_resp.json()["status"] == "cancelled"

    products = await client.get("/products")
    assert next(p for p in products.json() if p["id"] == product_id)["stock"] == 3


@pytest.mark.asyncio
async def test_duplicate_active_reservation(client: AsyncClient):
    product_resp = await client.post("/products", json={"name": "Watch", "stock": 5})
    product_id = product_resp.json()["id"]

    first = await client.post(
        "/reservations",
        json={"product_id": product_id, "user_id": "user-dup"},
    )
    assert first.status_code == 201

    second = await client.post(
        "/reservations",
        json={"product_id": product_id, "user_id": "user-dup"},
    )
    assert second.status_code == 409
    assert second.json()["error"]["code"] == "ACTIVE_RESERVATION_EXISTS"


@pytest.mark.asyncio
async def test_concurrent_last_unit(client: AsyncClient):
    product_resp = await client.post("/products", json={"name": "LastOne", "stock": 1})
    product_id = product_resp.json()["id"]

    async def reserve(user_id: str):
        return await client.post(
            "/reservations",
            json={"product_id": product_id, "user_id": user_id},
        )

    results = await asyncio.gather(
        reserve("user-a"),
        reserve("user-b"),
    )
    statuses = sorted(r.status_code for r in results)
    assert statuses == [201, 409]

    products = await client.get("/products")
    assert next(p for p in products.json() if p["id"] == product_id)["stock"] == 0

