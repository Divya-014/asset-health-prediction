from fastapi.testclient import TestClient

from app.database import Base, SessionLocal, engine
from app.main import app
from app.models.tables import Asset, User
from app.security import hash_password
from sqlalchemy import delete


def setup_module() -> None:
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        db.execute(delete(Asset))
        db.execute(delete(User))
        db.add_all(
            [
                User(
                    email="dashboard@example.com",
                    full_name="Dashboard User",
                    password_hash=hash_password("dashboard-password"),
                    role="Maintenance Manager",
                ),
                Asset(
                    name="Dashboard Pump",
                    asset_type="pump",
                    location="Plant",
                    serial_number="DASH-PUMP-001",
                ),
            ]
        )
        db.commit()


def test_dashboard_summary_and_trend():
    with TestClient(app) as client:
        login = client.post(
            "/auth/login",
            json={"email": "dashboard@example.com", "password": "dashboard-password"},
        )
        headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

        summary = client.get("/dashboard", headers=headers)
        assert summary.status_code == 200
        body = summary.json()
        assert body["insufficient_data"] >= 1
        assert body["open_work_orders"] >= 0

        trend = client.get("/dashboard/trend", headers=headers)
        assert trend.status_code == 200
        assert len(trend.json()) >= 1
