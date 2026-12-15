from datetime import datetime

from fastapi.testclient import TestClient
from sqlalchemy import delete, select

from app.database import Base, SessionLocal, engine
from app.main import app
from app.models.tables import Alert, Asset, HealthSnapshot, SensorReading, User, WorkOrder
from app.security import hash_password
from app.services.alerts import alert_service


def setup_module() -> None:
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        db.execute(delete(WorkOrder))
        db.execute(delete(Alert))
        db.execute(delete(HealthSnapshot))
        db.execute(delete(SensorReading))
        db.execute(delete(Asset))
        db.execute(delete(User))
        db.add_all(
            [
                User(
                    email="alert-admin@example.com",
                    full_name="Alert Admin",
                    password_hash=hash_password("admin-password"),
                    role="Admin",
                    is_active=True,
                ),
                User(
                    email="alert-tech@example.com",
                    full_name="Alert Technician",
                    password_hash=hash_password("tech-password"),
                    role="Technician",
                    is_active=True,
                ),
                Asset(
                    name="Alert Pump",
                    asset_type="pump",
                    location="Plant",
                    serial_number="ALERT-PUMP-001",
                ),
            ]
        )
        db.commit()


def login(email: str, password: str) -> tuple[TestClient, dict[str, str]]:
    client = TestClient(app)
    client.__enter__()
    response = client.post("/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200
    headers = {"Authorization": f"Bearer {response.json()['access_token']}"}
    return client, headers


def test_duplicate_alert_is_grouped_and_critical_creates_work_order():
    client, headers = login("alert-admin@example.com", "admin-password")
    try:
        with SessionLocal() as db:
            asset = db.scalar(select(Asset).where(Asset.serial_number == "ALERT-PUMP-001"))
            asset_id = asset.id
            db.add(
                SensorReading(
                    asset_id=asset_id,
                    timestamp=datetime.utcnow(),
                    temperature=95,
                    vibration=7,
                    pressure=5,
                    power_draw=20,
                    is_valid=True,
                )
            )
            snapshot = HealthSnapshot(
                asset_id=asset_id,
                scored_at=datetime.utcnow(),
                health_score=35,
                failure_probability=0.65,
                health_band="Critical",
                data_status="scored",
                is_stale=False,
            )
            db.add(snapshot)
            db.commit()
            db.refresh(snapshot)

            alert_service.process_snapshot(db, snapshot)
            alert_service.process_snapshot(db, snapshot)

        response = client.get("/alerts", headers=headers)
        assert response.status_code == 200
        alerts = response.json()
        critical = next(alert for alert in alerts if alert["issue_key"] == "low-health-critical")
        assert critical["occurrence_count"] == 2

        vibration = next(alert for alert in alerts if alert["issue_key"] == "out-of-range-vibration")
        assert vibration["status"] == "open"

        with SessionLocal() as db:
            work_orders = list(db.scalars(select(WorkOrder).where(WorkOrder.asset_id == asset_id)).all())
            assert len(work_orders) >= 1

        closed = client.post(f"/alerts/{critical['id']}/close", headers=headers)
        assert closed.status_code == 200
        assert closed.json()["status"] == "closed"
    finally:
        client.__exit__(None, None, None)


def test_technician_cannot_close_alert():
    client, headers = login("alert-tech@example.com", "tech-password")
    try:
        with SessionLocal() as db:
            alert = db.scalar(select(Alert).where(Alert.status == "open"))
        if alert is not None:
            response = client.post(f"/alerts/{alert.id}/close", headers=headers)
            assert response.status_code == 403
    finally:
        client.__exit__(None, None, None)
