import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from datetime import date, datetime, timedelta

from sqlalchemy import delete, select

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
    ("Chiller CH-01", "chiller", "Mechanical Room A", "Trane", "RTAC-250", "CH-001", True),
    ("Chiller CH-02", "chiller", "Mechanical Room B", "York", "YCAV-200", "CH-002", False),
    ("Chiller CH-03", "chiller", "North Plant", "Carrier", "Aquasnap-300", "CH-003", True),
    ("Pump P-101", "pump", "Basement - West", "Grundfos", "CR 32", "PUMP-101", True),
    ("Pump P-102", "pump", "Basement - East", "Xylem", "Bell & Gossett", "PUMP-102", False),
    ("Pump P-103", "pump", "Cooling Tower", "Grundfos", "NB", "PUMP-103", True),
    ("Generator G-01", "generator", "Emergency Plant", "Cummins", "C500", "GEN-001", True),
    ("Generator G-02", "generator", "South Utility", "CAT", "C18", "GEN-002", False),
    ("AHU-201", "ahu", "Floor 2 - East", "Trane", "M-Series", "AHU-201", True),
    ("AHU-202", "ahu", "Floor 2 - West", "Daikin", "SkyAir", "AHU-202", False),
    ("AHU-301", "ahu", "Floor 3 - Central", "Carrier", "39S", "AHU-301", True),
    ("AHU-401", "ahu", "Floor 4 - West", "Trane", "M-Series", "AHU-401", False),
    ("Elevator EL-01", "elevator", "Main Lobby", "Otis", "Gen2", "ELV-001", True),
    ("Elevator EL-02", "elevator", "Office Wing", "Schindler", "5500", "ELV-002", False),
    ("Elevator EL-03", "elevator", "South Tower", "Kone", "MonoSpace", "ELV-003", True),
    ("Booster Pump BP-01", "pump", "Water Plant", "Grundfos", "Hydro MPC", "BP-001", False),
    ("Fire Pump FP-01", "pump", "Fire Room", "Xylem", "Aurora", "FP-001", True),
    ("Cooling Tower CT-01", "pump", "Roof - South", "BAC", "Series 3000", "CT-001", True),
    ("Air Compressor AC-01", "pump", "Workshop", "Atlas Copco", "GA 30", "AC-001", False),
    ("Chilled Water Pump CP-01", "pump", "Chiller Plant", "Bell & Gossett", "e-1531", "CP-001", True),
    ("Emergency AHU-501", "ahu", "Emergency Floor", "Daikin", "Applied", "AHU-501", True),
    ("Service Elevator EL-04", "elevator", "Loading Dock", "Otis", "Gen3", "ELV-004", False),
    ("Standby Generator G-03", "generator", "West Utility", "Cummins", "C400", "GEN-003", True),
    ("Kitchen AHU-601", "ahu", "Kitchen Level", "Carrier", "38T", "AHU-601", True),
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
        technician_ids = [user.id for user in users if user.role == "Technician"]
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
                days=180,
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

        # Add realistic history and open work: this makes dashboards useful immediately.
        assets = list(db.scalars(select(Asset)).all())
        technician = db.scalar(select(User).where(User.role == "Technician").order_by(User.email))
        for index, asset in enumerate(assets):
            snapshot = db.scalar(
                select(HealthSnapshot)
                .where(HealthSnapshot.asset_id == asset.id)
                .order_by(HealthSnapshot.scored_at.desc())
            )
            base_score = snapshot.health_score if snapshot and snapshot.health_score is not None else (82 - (index % 5) * 8)
            for trend_index in range(12):
                score = max(18, min(98, int(base_score + (trend_index % 4 - 1) * 3 + ((index + trend_index) % 7))))
                db.add(
                    HealthSnapshot(
                        asset_id=asset.id,
                        scored_at=now - timedelta(days=(12 - trend_index) * 7),
                        health_score=score,
                        failure_probability=round((100 - score) / 100, 4),
                        health_band="Good" if score >= 75 else ("Watch" if score >= 50 else "Critical"),
                        rul_hours=(round(1800 + score * 18, 1) if score < 75 else None),
                        is_stale=False,
                        data_status="scored",
                    )
                )

            if index % 3 == 0:
                alert = Alert(
                    asset_id=asset.id,
                    issue_key=f"critical-review-{asset.serial_number}",
                    title="Elevated failure risk",
                    message=f"Predictive score requires review for {asset.name}.",
                    severity="high" if index % 6 else "critical",
                    status="open",
                    occurrence_count=1 + index % 4,
                    first_seen=now - timedelta(days=6 + index % 12),
                    last_seen=now - timedelta(hours=index % 18),
                )
                db.add(alert)
                db.flush()
                work_order = WorkOrder(
                    asset_id=asset.id,
                    alert_id=alert.id,
                    technician_id=technician.id if index % 2 == 0 else None,
                    title=f"Inspect {asset.name}",
                    description=f"Review recent sensor trends and inspect {asset.asset_type} systems.",
                    status="assigned" if index % 2 == 0 else "open",
                    priority="high" if alert.severity == "high" else "critical",
                    created_at=now - timedelta(days=1 + index % 5),
                )
                db.add(work_order)

            if index % 4 == 0:
                db.add(
                    MaintenanceHistory(
                        asset_id=asset.id,
                        performed_by=technician.full_name if technician else "Maintenance team",
                        work_done="Completed vibration and temperature inspection; no immediate replacement required.",
                        performed_at=now - timedelta(days=30 + index),
                        notes="Routine preventive maintenance.",
                    )
                )
        db.commit()

        print("Seed complete.")
        print("Admin: admin@example.com / admin123")
        print("Maintenance Manager: manager@example.com / manager123")
        print("Technician: tech@example.com / tech123")


if __name__ == "__main__":
    seed()
