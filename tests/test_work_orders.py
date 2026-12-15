from fastapi.testclient import TestClient
from sqlalchemy import delete, select

from app.database import Base, SessionLocal, engine
from app.main import app
from app.models.tables import Alert, Asset, MaintenanceHistory, SensorReading, User, WorkOrder
from app.security import hash_password


def setup_module() -> None:
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        db.execute(delete(MaintenanceHistory))
        db.execute(delete(WorkOrder))
        db.execute(delete(Alert))
        db.execute(delete(SensorReading))
        db.execute(delete(Asset))
        db.execute(delete(User))
        db.add_all(
            [
                User(
                    email="wo-manager@example.com",
                    full_name="Work Manager",
                    password_hash=hash_password("manager-password"),
                    role="Maintenance Manager",
                    is_active=True,
                ),
                User(
                    email="wo-tech@example.com",
                    full_name="Assigned Technician",
                    password_hash=hash_password("tech-password"),
                    role="Technician",
                    is_active=True,
                ),
                User(
                    email="wo-other-tech@example.com",
                    full_name="Other Technician",
                    password_hash=hash_password("other-password"),
                    role="Technician",
                    is_active=True,
                ),
                Asset(
                    name="Work Pump",
                    asset_type="pump",
                    location="Basement",
                    serial_number="WO-PUMP-001",
                ),
            ]
        )
        db.commit()


def login(email: str, password: str) -> tuple[TestClient, dict[str, str]]:
    client = TestClient(app)
    client.__enter__()
    response = client.post("/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200
    return client, {"Authorization": f"Bearer {response.json()['access_token']}"}


def test_create_assign_complete_and_save_history():
    manager, manager_headers = login("wo-manager@example.com", "manager-password")
    try:
        with SessionLocal() as db:
            asset = db.scalar(select(Asset).where(Asset.serial_number == "WO-PUMP-001"))
            asset_id = asset.id
            technician = db.scalar(select(User).where(User.email == "wo-tech@example.com"))
            technician_id = technician.id

        created = manager.post(
            "/work-orders",
            headers=manager_headers,
            json={
                "asset_id": asset_id,
                "title": "Inspect pump vibration",
                "description": "Inspect bearings and alignment.",
                "priority": "high",
            },
        )
        assert created.status_code == 201
        work_order = created.json()

        assigned = manager.patch(
            f"/work-orders/{work_order['id']}/assign",
            headers=manager_headers,
            json={"technician_id": technician_id},
        )
        assert assigned.status_code == 200
        assert assigned.json()["status"] == "assigned"
        assert assigned.json()["technician_id"] == technician_id

        technician_client, technician_headers = login("wo-tech@example.com", "tech-password")
        try:
            completed = technician_client.post(
                f"/work-orders/{work_order['id']}/complete",
                headers=technician_headers,
                json={
                    "work_done": "Checked bearings and aligned the motor.",
                    "notes": "No replacement required.",
                },
            )
            assert completed.status_code == 200
            assert completed.json()["status"] == "closed"
            assert completed.json()["work_done"].startswith("Checked")

            with SessionLocal() as db:
                history = db.scalar(
                    select(MaintenanceHistory).where(
                        MaintenanceHistory.work_order_id == work_order["id"]
                    )
                )
                assert history is not None
                assert history.asset_id == asset_id
                assert history.performed_by == "Assigned Technician"
        finally:
            technician_client.__exit__(None, None, None)

        listed = manager.get("/work-orders", headers=manager_headers)
        assert listed.status_code == 200
        assert any(item["id"] == work_order["id"] for item in listed.json())
    finally:
        manager.__exit__(None, None, None)


def test_technician_cannot_complete_unassigned_work_order():
    manager, manager_headers = login("wo-manager@example.com", "manager-password")
    other, other_headers = login("wo-other-tech@example.com", "other-password")
    try:
        with SessionLocal() as db:
            asset = db.scalar(select(Asset).where(Asset.serial_number == "WO-PUMP-001"))
            asset_id = asset.id

        created = manager.post(
            "/work-orders",
            headers=manager_headers,
            json={"asset_id": asset_id, "title": "Check pump pressure"},
        )
        work_order_id = created.json()["id"]

        response = other.post(
            f"/work-orders/{work_order_id}/complete",
            headers=other_headers,
            json={"work_done": "Inspection complete."},
        )
        assert response.status_code == 403
    finally:
        manager.__exit__(None, None, None)
        other.__exit__(None, None, None)
