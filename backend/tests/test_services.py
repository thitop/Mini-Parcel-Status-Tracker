import re

import pytest
from fakeredis.aioredis import FakeRedis

from app.cache import ParcelCache
from app.errors import InvalidStatusTransition, ParcelNotFound, TrackingNumberGenerationFailed
from app.schemas import ParcelCreate
from app.services import ParcelService
from app.status_rules import ParcelStatus
from tests.fakes import FakeParcelRepository

DATA = ParcelCreate(sender_name="Alice", receiver_name="Bob", destination="Bangkok")


@pytest.fixture
def repo():
    return FakeParcelRepository()


@pytest.fixture
def redis():
    return FakeRedis()


@pytest.fixture
def service(repo, redis):
    return ParcelService(repo, ParcelCache(redis, ttl_seconds=300))


def service_with_tracking(repo, redis, numbers):
    it = iter(numbers)
    return ParcelService(repo, ParcelCache(redis, ttl_seconds=300), tracking_generator=lambda: next(it))


async def test_create_always_pending_with_generated_tracking(service):
    parcel = await service.create(DATA)
    assert parcel.status == ParcelStatus.PENDING
    assert re.fullmatch(r"TH[23456789A-HJ-NP-Z]{12}", parcel.tracking_number)


async def test_create_retries_on_tracking_collision(repo, redis):
    await service_with_tracking(repo, redis, ["TH222222222222"]).create(DATA)
    svc = service_with_tracking(repo, redis, ["TH222222222222", "TH222222222222", "TH333333333333"])
    parcel = await svc.create(DATA)
    assert parcel.tracking_number == "TH333333333333"


async def test_create_gives_up_after_three_collisions(repo, redis):
    await service_with_tracking(repo, redis, ["TH222222222222"]).create(DATA)
    repo.create_calls = 0
    svc = service_with_tracking(repo, redis, ["TH222222222222"] * 10)
    with pytest.raises(TrackingNumberGenerationFailed):
        await svc.create(DATA)
    assert repo.create_calls == 3


async def test_get_miss_then_hit(service, repo):
    created = await service.create(DATA)
    first, hit1 = await service.get(created.id)
    second, hit2 = await service.get(created.id)
    assert (hit1, hit2) == (False, True)
    assert first == second == created
    assert repo.get_calls == 1


async def test_get_unknown_raises_not_found(service):
    with pytest.raises(ParcelNotFound):
        await service.get(999)


async def test_update_status_invalidates_cache(service):
    created = await service.create(DATA)
    await service.get(created.id)  # now cached as PENDING
    await service.update_status(created.id, ParcelStatus.PACKED)
    parcel, hit = await service.get(created.id)
    assert parcel.status == ParcelStatus.PACKED
    assert hit is False


async def test_invalid_transition_does_not_write(service, repo, redis):
    created = await service.create(DATA)
    await service.get(created.id)  # cached
    with pytest.raises(InvalidStatusTransition):
        await service.update_status(created.id, ParcelStatus.SHIPPED)
    assert repo.rows[created.id].status == ParcelStatus.PENDING
    assert await redis.exists(f"parcel:{created.id}")


async def test_update_unknown_raises_not_found(service):
    with pytest.raises(ParcelNotFound):
        await service.update_status(999, ParcelStatus.PACKED)


async def test_concurrent_update_returns_conflict(service, repo):
    created = await service.create(DATA)
    repo.simulate_race = True
    with pytest.raises(InvalidStatusTransition) as exc:
        await service.update_status(created.id, ParcelStatus.PACKED)
    assert "changed by another request (now CANCELLED)" in exc.value.message


async def test_list_pagination_math(service):
    empty = await service.list(page=1, page_size=10, status=None)
    assert (empty.items, empty.total, empty.total_pages) == ([], 0, 0)

    for _ in range(25):
        await service.create(DATA)
    first = await service.list(page=1, page_size=10, status=None)
    assert (len(first.items), first.total, first.total_pages) == (10, 25, 3)
    past_end = await service.list(page=5, page_size=10, status=None)
    assert (past_end.items, past_end.total) == ([], 25)


async def test_list_filters_by_status(service):
    a = await service.create(DATA)
    await service.create(DATA)
    await service.update_status(a.id, ParcelStatus.PACKED)
    packed = await service.list(page=1, page_size=10, status=ParcelStatus.PACKED)
    assert [p.id for p in packed.items] == [a.id]
    assert packed.total == 1
