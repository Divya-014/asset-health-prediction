from datetime import datetime

from fastapi.testclient import TestClient
from sqlalchemy import delete

from app.database import Base, SessionLocal, engine
from app.main import app
from app.models.tables import Asset, SensorReading, User
from app.security import hash_password


def setup_module() -> None:
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        db.execute(delete(SensorReading))
        db.execute(delete(Asset))
        db.execute(delete(User))
        db.add_all(
            [
                User(
                    email="reading-admin@example.com",
                    full_name="Reading Admin",
                    password_hash=hash_password("admin-password"),
                    role="Admin",
                    is_active=True,
                ),
                Asset(
                    name="Building Chiller",
                    asset_type="chiller",
                    location="Plant Room",
                    serial_number="CHILLER-001",
                ),
            ]
        )
        db.commit()


def login_and_get_ids() -> tuple[TestClient, dict[str, str], str]:
    client = TestClient(app)
    client.__enter__()
    login = client.post(
        "/auth/login",
        json={"email": "reading-admin@example.com", "password": "admin-password"},
    )
    assert login.status_code == 200
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    with SessionLocal() as db:
        from sqlalchemy import select

        asset = db.scalar(select(Asset).where(Asset.serial_number == "CHILLER-001"))
    return client, headers, asset.id


def test_single_batch_duplicate_and_out_of_order_readings():
    client, headers, asset_id = login_and_get_ids()
    try:
        first = client.post(
            f"/assets/{asset_id}/readings",
            headers=headers,
            json={
                "timestamp": "2026-01-02T10:00:00Z",
                "temperature": 45,
                "vibration": 1.5,
                "pressure": 8,
                "power_draw": 120,
                "runtime_hours": 100,
            },
        )
        assert first.status_code == 201

        duplicate = client.post(
            f"/assets/{asset_id}/readings",
            headers=headers,
            json={
                "timestamp": "2026-01-02T10:00:00Z",
                "temperature": 46,
                "vibration": 1.6,
                "pressure": 8,
                "power_draw": 121,
            },
        )
        assert duplicate.status_code == 409

        batch = client.post(
            f"/assets/{asset_id}/readings/batch",
            headers=headers,
            json=[
                {
                    "timestamp": "2026-01-02T12:00:00Z",
                    "temperature": 46,
                    "vibration": 1.7,
                    "pressure": 8,
                    "power_draw": 122,
                },
                {
                    "timestamp": "2026-01-02T11:00:00Z",
                    "temperature": 45,
                    "vibration": 1.6,
                    "pressure": 8,
                    "power_draw": 121,
                },
                {
                    "timestamp": "2026-01-02T12:00:00Z",
                    "temperature": 46,
                    "vibration": 1.7,
                    "pressure": 8,
                    "power_draw": 122,
                },
            ],
        )
        assert batch.status_code == 200
        assert batch.json()["accepted"] == 2
        assert batch.json()["duplicates"] == 1

        listed = client.get(
            f"/assets/{asset_id}/readings",
            headers=headers,
        )
        assert listed.status_code == 200
        timestamps = [item["timestamp"] for item in listed.json()]
        assert timestamps == sorted(timestamps)
    finally:
        client.__exit__(None, None, None)


def test_impossible_chiller_temperature_is_rejected():
    client, headers, asset_id = login_and_get_ids()
    try:
        response = client.post(
            f"/assets/{asset_id}/readings",
            headers=headers,
            json={
                "timestamp": "2026-01-03T10:00:00Z",
                "temperature": -5,
                "vibration": 1.5,
                "pressure": 8,
                "power_draw": 120,
            },
        )
        assert response.status_code == 422
        assert "Negative temperature" in response.json()["error"]["message"]
    finally:
        client.__exit__(None, None, None)


def test_csv_upload_accepts_sensor_rows():
    client, headers, asset_id = login_and_get_ids()
    try:
        csv_text = (
            "timestamp,temperature,vibration,pressure,power_draw,runtime_hours\n"
            "2026-01-04T10:00:00Z,44,1.4,8.1,118,200\n"
            "2026-01-04T11:00:00Z,45,1.5,8.0,119,201\n"
        )
        response = client.post(
            f"/assets/{asset_id}/readings/csv",
            headers=headers,
            files={"file": ("readings.csv", csv_text, "text/csv")},
        )
        assert response.status_code == 200
        assert response.json()["accepted"] == 2
    finally:
        client.__exit__(None, None, None)
