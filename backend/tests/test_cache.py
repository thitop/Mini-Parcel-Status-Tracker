import time
from datetime import datetime, timezone

import pytest
from fakeredis.aioredis import FakeRedis

from app.cache import ParcelCache, create_redis
from app.schemas import ParcelRead

NOW = datetime.now(timezone.utc)
PARCEL = ParcelRead(
    id=1,
    tracking_number="TH222222222222",
    sender_name="Alice",
    receiver_name="Bob",
    destination="Bangkok",
    status="PENDING",
    created_at=NOW,
    updated_at=NOW,
)


@pytest.fixture
def redis():
    return FakeRedis()


async def test_set_then_get_roundtrip(redis):
    cache = ParcelCache(redis, ttl_seconds=300)
    await cache.set(PARCEL)
    assert await cache.get(1) == PARCEL


async def test_get_missing_returns_none(redis):
    assert await ParcelCache(redis, ttl_seconds=300).get(1) is None


async def test_set_uses_configured_ttl(redis):
    await ParcelCache(redis, ttl_seconds=300).set(PARCEL)
    assert 0 < await redis.ttl("parcel:1") <= 300


async def test_invalidate_removes_key(redis):
    cache = ParcelCache(redis, ttl_seconds=300)
    await cache.set(PARCEL)
    await cache.invalidate(1)
    assert await cache.get(1) is None


async def test_redis_down_falls_back_fast():
    # The app's real client, pointed where nothing listens: a real connection error, no mock.
    cache = ParcelCache(create_redis("redis://127.0.0.1:1/0"), ttl_seconds=300)
    start = time.monotonic()
    assert await cache.get(1) is None
    await cache.set(PARCEL)
    await cache.invalidate(1)
    assert time.monotonic() - start < 3  # GET /parcels/{id} must not hang while Redis is down
