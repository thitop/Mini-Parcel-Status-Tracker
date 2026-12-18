from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from app.schemas import ParcelCreate, ParcelRead, StatusUpdate

VALID = {"sender_name": "Alice", "receiver_name": "Bob", "destination": "Bangkok"}


@pytest.mark.parametrize("field", list(VALID))
@pytest.mark.parametrize("value", ["", "   "])
def test_create_rejects_blank_and_whitespace(field, value):
    with pytest.raises(ValidationError):
        ParcelCreate(**{**VALID, field: value})


@pytest.mark.parametrize(("field", "max_len"), [("sender_name", 255), ("receiver_name", 255), ("destination", 500)])
def test_create_rejects_too_long(field, max_len):
    ParcelCreate(**{**VALID, field: "x" * max_len})
    with pytest.raises(ValidationError):
        ParcelCreate(**{**VALID, field: "x" * (max_len + 1)})


def test_create_strips_whitespace():
    parcel = ParcelCreate(**{**VALID, "destination": " Bangkok "})
    assert parcel.destination == "Bangkok"


def test_create_ignores_status_and_tracking_fields():
    parcel = ParcelCreate(**VALID, status="DELIVERED", tracking_number="MINE")
    assert not hasattr(parcel, "status")
    assert not hasattr(parcel, "tracking_number")


def test_status_update_rejects_unknown_status():
    with pytest.raises(ValidationError):
        StatusUpdate(status="FOO")


def test_parcel_read_includes_allowed_next():
    now = datetime.now(timezone.utc)
    parcel = ParcelRead(
        id=1, tracking_number="TH222222222222", status="PACKED", created_at=now, updated_at=now, **VALID
    )
    assert parcel.model_dump()["allowed_next_statuses"] == ["SHIPPED", "CANCELLED"]
