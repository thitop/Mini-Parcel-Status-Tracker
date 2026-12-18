from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints, computed_field

from app.status_rules import ParcelStatus, allowed_next

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)]
Destination = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]


class ParcelCreate(BaseModel):
    # status and tracking_number are set by the server; anything else sent is ignored.
    model_config = ConfigDict(extra="ignore")

    sender_name: Name
    receiver_name: Name
    destination: Destination


class StatusUpdate(BaseModel):
    status: ParcelStatus


class ParcelRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    tracking_number: str
    sender_name: str
    receiver_name: str
    destination: str
    status: ParcelStatus
    created_at: datetime
    updated_at: datetime

    @computed_field
    @property
    def allowed_next_statuses(self) -> list[ParcelStatus]:
        return allowed_next(self.status)


class ParcelListResponse(BaseModel):
    items: list[ParcelRead]
    total: int
    page: int
    page_size: int
    total_pages: int


class ErrorDetail(BaseModel):
    field: str
    message: str


class ErrorBody(BaseModel):
    code: str
    message: str
    details: list[ErrorDetail] | None = None


class ErrorResponse(BaseModel):
    error: ErrorBody
