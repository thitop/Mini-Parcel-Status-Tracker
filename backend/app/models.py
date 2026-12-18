from datetime import datetime

from sqlalchemy import BigInteger, DateTime, Enum, String, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from app.status_rules import ParcelStatus


class Base(DeclarativeBase):
    pass


class Parcel(Base):
    # Schema lives in db/init.sql; this mapping must match it.
    __tablename__ = "parcels"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    tracking_number: Mapped[str] = mapped_column(String(50), unique=True)
    sender_name: Mapped[str] = mapped_column(String(255))
    receiver_name: Mapped[str] = mapped_column(String(255))
    destination: Mapped[str] = mapped_column(String(500))
    status: Mapped[ParcelStatus] = mapped_column(Enum(ParcelStatus, native_enum=False, length=20))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
