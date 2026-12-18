import pytest

from app.errors import InvalidStatusTransition
from app.status_rules import ParcelStatus, allowed_next, ensure_transition, is_final

PENDING, PACKED, SHIPPED, DELIVERED, CANCELLED = (
    ParcelStatus.PENDING,
    ParcelStatus.PACKED,
    ParcelStatus.SHIPPED,
    ParcelStatus.DELIVERED,
    ParcelStatus.CANCELLED,
)

VALID = [
    (PENDING, PACKED),
    (PACKED, SHIPPED),
    (SHIPPED, DELIVERED),
    (PENDING, CANCELLED),
    (PACKED, CANCELLED),
]

INVALID = [
    (PENDING, SHIPPED),  # skips a step
    (PENDING, DELIVERED),  # skips a step
    (PACKED, PENDING),  # goes backwards
    (SHIPPED, PACKED),  # goes backwards
    (SHIPPED, CANCELLED),  # cancel after shipping
    (DELIVERED, CANCELLED),  # final status
    (CANCELLED, PENDING),  # final status
    (DELIVERED, SHIPPED),  # final status
    (PENDING, PENDING),  # same status
]


@pytest.mark.parametrize(("current", "target"), VALID)
def test_valid_transitions_pass(current, target):
    ensure_transition(current, target)


@pytest.mark.parametrize(("current", "target"), INVALID)
def test_invalid_transitions_raise(current, target):
    with pytest.raises(InvalidStatusTransition):
        ensure_transition(current, target)


def test_skip_message_lists_allowed():
    with pytest.raises(InvalidStatusTransition) as exc:
        ensure_transition(PENDING, SHIPPED)
    assert exc.value.message == "Cannot change status from PENDING to SHIPPED. Allowed next: PACKED, CANCELLED"
    assert exc.value.status_code == 409
    assert exc.value.code == "INVALID_STATUS_TRANSITION"


def test_final_status_message():
    with pytest.raises(InvalidStatusTransition) as exc:
        ensure_transition(DELIVERED, CANCELLED)
    assert exc.value.message == "Parcel is already DELIVERED (final status) and cannot be changed"


def test_allowed_next_and_is_final():
    assert allowed_next(PENDING) == [PACKED, CANCELLED]
    assert allowed_next(DELIVERED) == []
    assert is_final(DELIVERED) and is_final(CANCELLED)
    assert not is_final(SHIPPED)
