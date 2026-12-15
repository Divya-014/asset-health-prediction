import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from datetime import date, datetime, timedelta

from sqlalchemy import delete

from app.database import Base, SessionLocal, engine
from app.models.tables import (
    Alert,
    Asset,
    HealthSnapshot,
    MaintenanceHistory,
    SensorReading,
    User,
    WorkOrder,
)
from app.security import hash_password
from app.services.scoring import scoring_service
from ml.simulator import simulate_asset


DEMO_ASSETS = [
    ("Chiller 1", "chiller", "Roof - Zone A", "TRANE", "RTAC-250", "CH-001", True),
    ("Pump 1", "pump", "Basement - Mechanical", "Grundfos", "CR 32", "PUMP-001", True),
    ("Generator 1", "generator", "Emergency Room", "Cummins", "C500", "GEN-001", True),
    ("AHU 1", "ahu", "Floor 2", "Trane", "M-Series", "AHU-001", False),
    ("Elevator 1", "elevator", "Main Lobby", "Otis", "Gen2", "ELV-001", True),
]


def seed() -> None:
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        # Seed tables are reset so repeated runs are safe.
        db.execute(delete(MaintenanceHistory))
        db.execute(delete(WorkOrder))
        db.execute(delete(Alert))
        db.execute(delete(HealthSnapshot))
        db.execute(delete(SensorReading))
        db.execute(delete(Asset))
        db.execute(delete(User))

        users = [
            User(
                email="admin@example.com",
                full_name="Demo Admin",
                password_hash=hash_password("admin123"),
                role="Admin",
            ),
            User(
                email="manager@example.com",
                full_name="Demo Maintenance Manager",
                password_hash=hash_password("manager123"),
                role="Maintenance Manager",
            ),
            User(
                email="tech@example.com",
                full_name="Demo Technician",
                password_hash=hash_password("tech123"),
                role="Technician",
            ),
        ]
        db.add_all(users)
        db.flush()

        now = datetime.utcnow()
        asset_ids = []
        for index, (name, asset_type, location, make, model, serial, will_fail) in enumerate(DEMO_ASSETS):
            asset = Asset(
                name=name,
                asset_type=asset_type,
                location=location,
                make=make,
                model=model,
                serial_number=serial,
                install_date=date(2022, 1, (index % 28) + 1),
                is_active=True,
            )
            db.add(asset)
            db.flush()
            asset_ids.append(asset.id)

            simulated = simulate_asset(
                asset_id=asset.id,
                asset_type=asset_type,
                days=120,
                will_fail=will_fail,
                seed=index + 10,
            )
            max_hour = int(simulated["hour"].max())
            for _, row in simulated.iterrows():
                timestamp = now - timedelta(hours=max_hour - int(row["hour"]))
                db.add(
                    SensorReading(
                        asset_id=asset.id,
                        timestamp=timestamp,
                        temperature=float(row["temperature"]),
                        vibration=float(row["vibration"]),
                        pressure=float(row["pressure"]),
                        power_draw=float(row["power_draw"]),
                        runtime_hours=float(row["hour"]),
                        is_valid=True,
                    )
                )

        db.commit()

        for asset_id in asset_ids:
            scoring_service.score_asset(db, asset_id)

        print("Seed complete.")
        print("Admin: admin@example.com / admin123")
        print("Maintenance Manager: manager@example.com / manager123")
        print("Technician: tech@example.com / tech123")


if __name__ == "__main__":
    seed()
