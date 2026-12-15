from datetime import datetime, timedelta

from fastapi.testclient import TestClient
from sqlalchemy import delete, select

from app.database import Base, SessionLocal, engine
from app.main import app
from app.models.tables import Asset, HealthSnapshot, SensorReading, User
from app.security import hash_password


def setup_module() -> None:
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        db.execute(delete(HealthSnapshot))
        db.execute(delete(SensorReading))
        db.execute(delete(Asset))
        db.execute(delete(User))
        db.add_all(
            [
                User(
                    email="score-admin@example.com",
                    full_name="Score Admin",
                    password_hash=hash_password("admin-password"),
                    role="Admin",
                    is_active=True,
                ),
                Asset(
                    name="New Pump",
                    asset_type="pump",
                    location="Basement",
                    serial_number="SCORE-PUMP-001",
                ),
                Asset(
                    name="Old Chiller",
                    asset_type="chiller",
                    location="Roof",
                    serial_number="SCORE-CHILLER-001",
                ),
            ]
        )
        db.commit()


def login_and_headers() -> tuple[TestClient, dict[str, str], dict[str, str]]:
    client = TestClient(app)
    client.__enter__()
    login = client.post(
        "/auth/login",
        json={"email": "score-admin@example.com", "password": "admin-password"},
    )
    assert login.status_code == 200
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    with SessionLocal() as db:
        assets = {
            asset.serial_number: asset.id
            for asset in db.scalars(select(Asset)).all()
        }
    return client, headers, assets


def test_new_asset_returns_insufficient_data_not_score():
    client, headers, assets = login_and_headers()
    try:
        response = client.post(
            f"/assets/{assets['SCORE-PUMP-001']}/score",
            headers=headers,
        )
        assert response.status_code == 200
        body = response.json()
        assert body["data_status"] == "insufficient data"
        assert body["health_score"] is None
        assert body["health_band"] is None
        assert body["top_reasons"] == []
    finally:
        client.__exit__(None, None, None)


def test_delayed_readings_are_stale_and_not_scored():
    client, headers, assets = login_and_headers()
    asset_id = assets["SCORE-CHILLER-001"]

    with SessionLocal() as db:
        latest = datetime.utcnow() - timedelta(days=5)
        for index in range(72):
            db.add(
                SensorReading(
                    asset_id=asset_id,
                    timestamp=latest - timedelta(hours=72 - index),
                    temperature=45,
                    vibration=1.5,
                    pressure=8,
                    power_draw=120,
                    is_valid=True,
                )
            )
        db.commit()

    try:
        response = client.post(
            f"/assets/{asset_id}/score",
            headers=headers,
        )
        assert response.status_code == 200
        body = response.json()
        assert body["data_status"] == "stale"
        assert body["is_stale"] is True
        assert body["health_score"] is None
        assert body["health_band"] is None
    finally:
        client.__exit__(None, None, None)


def test_72_recent_readings_return_a_real_score_and_reasons():
    client, headers, assets = login_and_headers()
    asset_id = assets["SCORE-PUMP-001"]

    with SessionLocal() as db:
        latest = datetime.utcnow()
        for index in range(72):
            db.add(
                SensorReading(
                    asset_id=asset_id,
                    timestamp=latest - timedelta(hours=72 - index),
                    temperature=58 + index * 0.12,
                    vibration=2.0 + index * 0.025,
                    pressure=5 - index * 0.005,
                    power_draw=15 + index * 0.1,
                    is_valid=True,
                )
            )
        db.commit()

    try:
        response = client.post(
            f"/assets/{asset_id}/score",
            headers=headers,
        )
        assert response.status_code == 200
        body = response.json()
        assert body["data_status"] == "scored"
        assert body["is_stale"] is False
        assert body["health_score"] is not None
        assert body["health_band"] in {"Good", "Watch", "Critical"}
        assert len(body["top_reasons"]) == 3
        if body["health_band"] == "Good":
            assert body["rul_hours"] is None
        else:
            assert body["rul_hours"] is not None
    finally:
        client.__exit__(None, None, None)
