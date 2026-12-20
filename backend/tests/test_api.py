import re

import pytest
from fakeredis.aioredis import FakeRedis
from fastapi.testclient import TestClient

from app.cache import ParcelCache
from app.main import create_app
from app.routers.parcels import get_parcel_service
from app.services import ParcelService
from tests.fakes import FakeParcelRepository

BODY = {"sender_name": "Alice", "receiver_name": "Bob", "destination": "Bangkok"}


@pytest.fixture
def client():
    app = create_app()
    service = ParcelService(FakeParcelRepository(), ParcelCache(FakeRedis(), ttl_seconds=300))
    app.dependency_overrides[get_parcel_service] = lambda: service
    return TestClient(app)


def create(client, **overrides):
    res = client.post("/parcels", json={**BODY, **overrides})
    assert res.status_code == 201, res.text
    return res.json()


def test_create_returns_201_pending(client):
    parcel = create(client)
    assert parcel["status"] == "PENDING"
    assert parcel["allowed_next_statuses"] == ["PACKED", "CANCELLED"]


def test_create_blank_field_returns_422_validation_error(client):
    res = client.post("/parcels", json={**BODY, "sender_name": "   "})
    assert res.status_code == 422
    error = res.json()["error"]
    assert error["code"] == "VALIDATION_ERROR"
    assert error["details"][0]["field"] == "body.sender_name"


def test_create_ignores_client_tracking_number(client):
    parcel = create(client, tracking_number="MINE", status="DELIVERED")
    assert re.fullmatch(r"TH[23456789A-HJ-NP-Z]{12}", parcel["tracking_number"])
    assert parcel["status"] == "PENDING"


def test_get_unknown_returns_404(client):
    res = client.get("/parcels/999")
    assert res.status_code == 404
    assert res.json() == {"error": {"code": "PARCEL_NOT_FOUND", "message": "Parcel 999 not found"}}


@pytest.mark.parametrize("bad_id", ["0", "-1", "abc", "99999999999999999999"])
def test_get_rejects_invalid_id(client, bad_id):
    assert client.get(f"/parcels/{bad_id}").status_code == 422


def test_get_sets_x_cache_header(client):
    parcel = create(client)
    first = client.get(f"/parcels/{parcel['id']}")
    second = client.get(f"/parcels/{parcel['id']}")
    assert (first.headers["X-Cache"], second.headers["X-Cache"]) == ("MISS", "HIT")
    assert first.json() == second.json() == parcel


def test_update_status_happy_path(client):
    parcel = create(client)
    res = client.patch(f"/parcels/{parcel['id']}/status", json={"status": "PACKED"})
    assert res.status_code == 200
    assert res.json()["status"] == "PACKED"
    assert client.get(f"/parcels/{parcel['id']}").json()["status"] == "PACKED"


def test_skip_status_returns_409(client):
    parcel = create(client)
    res = client.patch(f"/parcels/{parcel['id']}/status", json={"status": "SHIPPED"})
    assert res.status_code == 409
    assert res.json()["error"]["code"] == "INVALID_STATUS_TRANSITION"


def test_update_unknown_status_value_returns_422(client):
    parcel = create(client)
    res = client.patch(f"/parcels/{parcel['id']}/status", json={"status": "FOO"})
    assert res.status_code == 422


def test_update_unknown_parcel_returns_404(client):
    res = client.patch("/parcels/999/status", json={"status": "PACKED"})
    assert res.status_code == 404


@pytest.mark.parametrize(
    "query",
    ["page=0", "page_size=0", "page_size=101", "status=FOO", "page=1000001", "page=99999999999999999999"],
)
def test_list_rejects_bad_params(client, query):
    res = client.get(f"/parcels?{query}")
    assert res.status_code == 422
    assert res.json()["error"]["code"] == "VALIDATION_ERROR"


def test_list_filters_by_status(client):
    a = create(client)
    create(client)
    client.patch(f"/parcels/{a['id']}/status", json={"status": "PACKED"})
    body = client.get("/parcels?status=PACKED").json()
    assert [p["id"] for p in body["items"]] == [a["id"]]
    assert (body["total"], body["page"], body["page_size"], body["total_pages"]) == (1, 1, 10, 1)


def test_unexpected_error_returns_500_envelope():
    app = create_app()

    def broken_service():
        raise RuntimeError("database is down")

    app.dependency_overrides[get_parcel_service] = broken_service
    res = TestClient(app, raise_server_exceptions=False).get("/parcels/1")
    assert res.status_code == 500
    assert res.json() == {"error": {"code": "INTERNAL_ERROR", "message": "Internal server error"}}
