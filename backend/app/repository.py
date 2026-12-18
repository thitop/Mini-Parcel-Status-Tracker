from sqlalchemy import func, insert, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.errors import DuplicateTrackingNumber
from app.models import Parcel
from app.schemas import ParcelCreate
from app.status_rules import ParcelStatus

# Postgres' default name for the UNIQUE constraint on parcels.tracking_number (db/init.sql)
TRACKING_UNIQUE_CONSTRAINT = "parcels_tracking_number_key"


class ParcelRepository:
    """All SQL for parcels lives here."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, data: ParcelCreate, tracking_number: str) -> Parcel:
        stmt = (
            insert(Parcel)
            .values(**data.model_dump(), tracking_number=tracking_number, status=ParcelStatus.PENDING)
            .returning(Parcel)
        )
        try:
            parcel = await self.session.scalar(stmt)
            await self.session.commit()
        except IntegrityError as e:
            await self.session.rollback()
            if TRACKING_UNIQUE_CONSTRAINT in str(e.orig):
                raise DuplicateTrackingNumber(tracking_number) from e
            raise
        return parcel

    async def get(self, parcel_id: int) -> Parcel | None:
        # populate_existing: always read the DB, never a stale copy cached in this session
        return await self.session.get(Parcel, parcel_id, populate_existing=True)

    async def list(self, page: int, page_size: int, status: ParcelStatus | None) -> tuple[list[Parcel], int]:
        filters = [Parcel.status == status] if status else []
        total = await self.session.scalar(select(func.count()).select_from(Parcel).where(*filters))
        rows = await self.session.scalars(
            select(Parcel)
            .where(*filters)
            .order_by(Parcel.created_at.desc(), Parcel.id.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        return list(rows), total

    async def update_status(self, parcel_id: int, expected: ParcelStatus, new: ParcelStatus) -> Parcel | None:
        # Only updates if nobody changed the status since we read it; None means we lost that race.
        stmt = (
            update(Parcel)
            .where(Parcel.id == parcel_id, Parcel.status == expected)
            .values(status=new, updated_at=func.now())
            .returning(Parcel)
        )
        parcel = await self.session.scalar(stmt)
        await self.session.commit()
        return parcel
