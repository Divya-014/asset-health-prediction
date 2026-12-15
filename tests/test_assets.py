from fastapi.testclient import TestClient
from sqlalchemy import delete

from app.database import Base, SessionLocal, engine
from app.main import app
from app.models.tables import Asset, MaintenanceHistory, SensorReading, User
from app.security import hash_password


def setup_module() -> None:
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        db.execute(delete(MaintenanceHistory))
        db.execute(delete(SensorReading))
        db.execute(delete(Asset))
        db.execute(delete(User))
        db.add_all(
            [
                User(
                    email="asset-admin@example.com",
                    full_name="Asset Admin",
                    password_hash=hash_password("admin-password"),
                    role="Admin",
                    is_active=True,
                ),
                User(
                    email="asset-tech@example.com",
                    full_name="Asset Technician",
                    password_hash=hash_password("tech-password"),
                    role="Technician",
                    is_active=True,
                ),
            ]
        )
        db.commit()


def login(client: TestClient, email: str, password: str) -> dict[str, str]:
    response = client.post(
        "/auth/login",
        json={"email": email, "password": password},
    )
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def test_asset_crud_and_maintenance_history():
    with TestClient(app) as client:
        admin_headers = login(client, "asset-admin@example.com", "admin-password")
        tech_headers = login(client, "asset-tech@example.com", "tech-password")

        forbidden = client.post(
            "/assets",
            headers=tech_headers,
            json={
                "name": "Roof Pump",
                "asset_type": "pump",
                "location": "Roof",
                "serial_number": "PUMP-001",
            },
        )
        assert forbidden.status_code == 403

        created = client.post(
            "/assets",
            headers=admin_headers,
            json={
                "name": "Roof Pump",
                "asset_type": "pump",
                "location": "Roof",
                "make": "Grundfos",
                "model": "CR 32",
                "serial_number": "PUMP-001",
                "install_date": "2024-01-15",
            },
        )
        assert created.status_code == 201
        asset = created.json()

        duplicate = client.post(
            "/assets",
            headers=admin_headers,
            json={
                "name": "Another Pump",
                "asset_type": "pump",
                "location": "Basement",
                "serial_number": "PUMP-001",
            },
        )
        assert duplicate.status_code == 409

        fetched = client.get(f"/assets/{asset['id']}", headers=tech_headers)
        assert fetched.status_code == 200

        updated = client.patch(
            f"/assets/{asset['id']}",
            headers=admin_headers,
            json={"location": "Mechanical Room", "is_active": True},
        )
        assert updated.status_code == 200
        assert updated.json()["location"] == "Mechanical Room"

        maintenance = client.post(
            f"/assets/{asset['id']}/maintenance",
            headers=tech_headers,
            json={
                "work_done": "Inspected bearings and cleaned inlet strainer.",
                "notes": "No leak found.",
            },
        )
        assert maintenance.status_code == 201

        history = client.get(
            f"/assets/{asset['id']}/maintenance",
            headers=tech_headers,
        )
        assert history.status_code == 200
        assert len(history.json()) == 1
        assert history.json()[0]["work_done"].startswith("Inspected")

        deleted = client.delete(f"/assets/{asset['id']}", headers=admin_headers)
        assert deleted.status_code == 204

        active_list = client.get("/assets", headers=tech_headers)
        assert asset["id"] not in [item["id"] for item in active_list.json()]


def test_invalid_asset_type_is_rejected():
    with TestClient(app) as client:
        admin_headers = login(client, "asset-admin@example.com", "admin-password")
        response = client.post(
            "/assets",
            headers=admin_headers,
            json={"name": "Bad Asset", "asset_type": "fan", "location": "Roof"},
        )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
