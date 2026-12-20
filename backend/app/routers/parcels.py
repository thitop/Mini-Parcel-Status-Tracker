from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.cache import ParcelCache, get_redis
from app.config import get_settings
from app.database import get_session
from app.repository import ParcelRepository
from app.schemas import ErrorResponse, ParcelCreate, ParcelListResponse, ParcelRead, StatusUpdate
from app.services import ParcelService
from app.status_rules import ParcelStatus

router = APIRouter(prefix="/parcels", tags=["parcels"])

# Must fit Postgres BIGINT, or a huge id would become a 500 instead of a 422.
ParcelId = Annotated[int, Path(gt=0, le=2**63 - 1)]


def errors(*codes: int) -> dict:
    return {code: {"model": ErrorResponse} for code in codes}


def get_parcel_service(session: AsyncSession = Depends(get_session)) -> ParcelService:
    return ParcelService(ParcelRepository(session), ParcelCache(get_redis(), get_settings().cache_ttl_seconds))


Service = Annotated[ParcelService, Depends(get_parcel_service)]


@router.post(
    "",
    status_code=201,
    response_model=ParcelRead,
    summary="Create a parcel (status starts as PENDING, tracking number is generated)",
    responses=errors(422, 500),
)
async def create_parcel(body: ParcelCreate, service: Service):
    return await service.create(body)


@router.get("", response_model=ParcelListResponse, summary="List parcels, newest first", responses=errors(422))
async def list_parcels(
    service: Service,
    page: Annotated[int, Query(ge=1, le=1_000_000)] = 1,  # bound keeps OFFSET inside BIGINT
    page_size: Annotated[int, Query(ge=1, le=100)] = 10,
    status: ParcelStatus | None = None,
):
    return await service.list(page, page_size, status)


@router.get(
    "/{parcel_id}",
    response_model=ParcelRead,
    summary="Get a parcel by id (cached in Redis; X-Cache header shows HIT or MISS)",
    responses=errors(404, 422),
)
async def get_parcel(parcel_id: ParcelId, response: Response, service: Service):
    parcel, cache_hit = await service.get(parcel_id)
    response.headers["X-Cache"] = "HIT" if cache_hit else "MISS"
    return parcel


@router.patch(
    "/{parcel_id}/status",
    response_model=ParcelRead,
    summary="Change status: PENDING → PACKED → SHIPPED → DELIVERED, or CANCELLED from PENDING/PACKED",
    responses=errors(404, 409, 422),
)
async def update_parcel_status(parcel_id: ParcelId, body: StatusUpdate, service: Service):
    return await service.update_status(parcel_id, body.status)
