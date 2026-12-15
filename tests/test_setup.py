import app.models  # noqa: F401
from fastapi.testclient import TestClient
from sqlalchemy import inspect

from app.database import Base, engine
from app.main import app


def test_app_and_all_database_tables_exist():
    Base.metadata.create_all(bind=engine)
    with TestClient(app) as client:
        response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"

    table_names = set(inspect(engine).get_table_names())
    assert {
        "users",
        "assets",
        "sensor_readings",
        "health_snapshots",
        "alerts",
        "work_orders",
        "maintenance_history",
    }.issubset(table_names)
