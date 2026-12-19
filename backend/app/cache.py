import logging
from functools import lru_cache

from redis.asyncio import Redis
from redis.asyncio.retry import Retry
from redis.backoff import NoBackoff
from redis.exceptions import RedisError

from app.config import get_settings
from app.schemas import ParcelRead

logger = logging.getLogger(__name__)


def create_redis(url: str) -> Redis:
    # Short timeouts, no retry: redis-py's default backoff would stall every request while Redis is down.
    return Redis.from_url(url, socket_connect_timeout=0.5, socket_timeout=0.5, retry=Retry(NoBackoff(), 0))


@lru_cache
def get_redis() -> Redis:
    return create_redis(get_settings().redis_url)


class ParcelCache:
    """Cache-aside for GET /parcels/{id}. Fails open: if Redis is down we just read the DB."""

    def __init__(self, redis: Redis, ttl_seconds: int):
        self.redis = redis
        self.ttl_seconds = ttl_seconds

    @staticmethod
    def cache_key(parcel_id: int) -> str:
        return f"parcel:{parcel_id}"

    async def get(self, parcel_id: int) -> ParcelRead | None:
        try:
            raw = await self.redis.get(self.cache_key(parcel_id))
        except RedisError as e:
            logger.warning("Redis get failed, falling back to DB: %s", e)
            return None
        return ParcelRead.model_validate_json(raw) if raw else None

    async def set(self, parcel: ParcelRead) -> None:
        try:
            await self.redis.set(self.cache_key(parcel.id), parcel.model_dump_json(), ex=self.ttl_seconds)
        except RedisError as e:
            logger.warning("Redis set failed: %s", e)

    async def invalidate(self, parcel_id: int) -> None:
        try:
            await self.redis.delete(self.cache_key(parcel_id))
        except RedisError as e:
            # The TTL still bounds how long a stale entry can live.
            logger.warning("Redis invalidate failed: %s", e)
