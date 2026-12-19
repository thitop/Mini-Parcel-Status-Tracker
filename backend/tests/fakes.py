from datetime import datetime, timezone
from types import SimpleNamespace

from app.errors import DuplicateTrackingNumber
from app.status_rules import ParcelStatus


class FakeParcelRepository:
    """In-memory stand-in for ParcelRepository (same method names and signatures)."""

    def __init__(self):
        self.rows: dict[int, SimpleNamespace] = {}
        self.get_calls = 0
        self.create_calls = 0
        self.simulate_race = False  # update_status loses to "another request" that cancels the parcel

    async def create(self, data, tracking_number):
        self.create_calls += 1
        if any(r.tracking_number == tracking_number for r in self.rows.values()):
            raise DuplicateTrackingNumber(tracking_number)
        now = datetime.now(timezone.utc)
        row = SimpleNamespace(
            id=len(self.rows) + 1,
            tracking_number=tracking_number,
            status=ParcelStatus.PENDING,
            created_at=now,
            updated_at=now,
            **data.model_dump(),
        )
        self.rows[row.id] = row
        return row

    async def get(self, parcel_id):
        self.get_calls += 1
        return self.rows.get(parcel_id)

    async def list(self, page, page_size, status):
        rows = [r for r in reversed(self.rows.values()) if status is None or r.status == status]
        start = (page - 1) * page_size
        return rows[start : start + page_size], len(rows)

    async def update_status(self, parcel_id, expected, new):
        row = self.rows.get(parcel_id)
        if self.simulate_race:
            row.status = ParcelStatus.CANCELLED
        if row is None or row.status != expected:
            return None
        row.status = new
        row.updated_at = datetime.now(timezone.utc)
        return row
