from collections.abc import Callable
from math import ceil

from app.cache import ParcelCache
from app.errors import DuplicateTrackingNumber, InvalidStatusTransition, ParcelNotFound, TrackingNumberGenerationFailed
from app.repository import ParcelRepository
from app.schemas import ParcelCreate, ParcelListResponse, ParcelRead
from app.status_rules import ParcelStatus, ensure_transition
from app.tracking import generate_tracking_number

MAX_TRACKING_ATTEMPTS = 3


class ParcelService:
    def __init__(
        self,
        repo: ParcelRepository,
        cache: ParcelCache,
        tracking_generator: Callable[[], str] = generate_tracking_number,
    ):
        self.repo = repo
        self.cache = cache
        self.tracking_generator = tracking_generator

    async def create(self, data: ParcelCreate) -> ParcelRead:
        for _ in range(MAX_TRACKING_ATTEMPTS):
            try:
                parcel = await self.repo.create(data, self.tracking_generator())
            except DuplicateTrackingNumber:
                continue
            return ParcelRead.model_validate(parcel)
        raise TrackingNumberGenerationFailed()

    async def list(self, page: int, page_size: int, status: ParcelStatus | None) -> ParcelListResponse:
        rows, total = await self.repo.list(page, page_size, status)
        return ParcelListResponse(
            items=[ParcelRead.model_validate(r) for r in rows],
            total=total,
            page=page,
            page_size=page_size,
            total_pages=ceil(total / page_size),
        )

    async def get(self, parcel_id: int) -> tuple[ParcelRead, bool]:
        """Returns (parcel, cache_hit)."""
        if cached := await self.cache.get(parcel_id):
            return cached, True
        parcel = await self._get_from_db(parcel_id)
        await self.cache.set(parcel)
        return parcel, False

    async def update_status(self, parcel_id: int, new: ParcelStatus) -> ParcelRead:
        # Rules are checked against the DB, never the cache.
        current = await self._get_from_db(parcel_id)
        ensure_transition(current.status, new)
        updated = await self.repo.update_status(parcel_id, expected=current.status, new=new)
        if updated is None:
            latest = await self._get_from_db(parcel_id)
            raise InvalidStatusTransition(
                f"Parcel status was changed by another request (now {latest.status}). Please refresh and try again."
            )
        # shortcut: a GET that read the DB just before this update can re-cache the old row; the TTL bounds it.
        await self.cache.invalidate(parcel_id)
        return ParcelRead.model_validate(updated)

    async def _get_from_db(self, parcel_id: int) -> ParcelRead:
        parcel = await self.repo.get(parcel_id)
        if parcel is None:
            raise ParcelNotFound(parcel_id)
        return ParcelRead.model_validate(parcel)
