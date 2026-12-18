from enum import StrEnum

from app.errors import InvalidStatusTransition


class ParcelStatus(StrEnum):
    PENDING = "PENDING"
    PACKED = "PACKED"
    SHIPPED = "SHIPPED"
    DELIVERED = "DELIVERED"
    CANCELLED = "CANCELLED"


# The single source of truth for status rules. A status with no next status is final.
ALLOWED_TRANSITIONS: dict[ParcelStatus, frozenset[ParcelStatus]] = {
    ParcelStatus.PENDING: frozenset({ParcelStatus.PACKED, ParcelStatus.CANCELLED}),
    ParcelStatus.PACKED: frozenset({ParcelStatus.SHIPPED, ParcelStatus.CANCELLED}),
    ParcelStatus.SHIPPED: frozenset({ParcelStatus.DELIVERED}),
    ParcelStatus.DELIVERED: frozenset(),
    ParcelStatus.CANCELLED: frozenset(),
}


def allowed_next(status: ParcelStatus) -> list[ParcelStatus]:
    return [s for s in ParcelStatus if s in ALLOWED_TRANSITIONS[status]]


def is_final(status: ParcelStatus) -> bool:
    return not ALLOWED_TRANSITIONS[status]


def ensure_transition(current: ParcelStatus, target: ParcelStatus) -> None:
    if is_final(current):
        raise InvalidStatusTransition(f"Parcel is already {current} (final status) and cannot be changed")
    if target not in ALLOWED_TRANSITIONS[current]:
        allowed = ", ".join(allowed_next(current))
        raise InvalidStatusTransition(f"Cannot change status from {current} to {target}. Allowed next: {allowed}")
