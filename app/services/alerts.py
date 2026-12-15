from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.tables import Alert, Asset, HealthSnapshot, SensorReading, WorkOrder


SENSOR_LIMITS = {
    "pump": {"temperature": 90, "vibration": 6, "pressure": 12, "power_draw": 100},
    "chiller": {"temperature": 80, "vibration": 5, "pressure": 15, "power_draw": 300},
    "generator": {"temperature": 110, "vibration": 8, "pressure": 10, "power_draw": 500},
    "ahu": {"temperature": 90, "vibration": 5, "pressure": 10, "power_draw": 100},
    "elevator": {"temperature": 90, "vibration": 5, "pressure": 10, "power_draw": 100},
}


class AlertService:
    def group_alert(
        self,
        db: Session,
        asset_id: str,
        issue_key: str,
        title: str,
        message: str,
        severity: str,
    ) -> Alert:
        now = datetime.utcnow()
        alert = db.scalar(
            select(Alert).where(
                Alert.asset_id == asset_id,
                Alert.issue_key == issue_key,
                Alert.status == "open",
            )
        )
        if alert is not None:
            alert.occurrence_count += 1
            alert.last_seen = now
            alert.message = message
            db.commit()
            db.refresh(alert)
            return alert

        alert = Alert(
            asset_id=asset_id,
            issue_key=issue_key,
            title=title,
            message=message,
            severity=severity,
            status="open",
            occurrence_count=1,
            first_seen=now,
            last_seen=now,
        )
        db.add(alert)
        db.flush()

        if severity in {"high", "critical"}:
            existing_work_order = db.scalar(
                select(WorkOrder).where(
                    WorkOrder.alert_id == alert.id,
                    WorkOrder.status != "closed",
                )
            )
            if existing_work_order is None:
                db.add(
                    WorkOrder(
                        asset_id=asset_id,
                        alert_id=alert.id,
                        title=f"Investigate {title}",
                        description=message,
                        status="open",
                        priority="high" if severity == "high" else "critical",
                    )
                )
        db.commit()
        db.refresh(alert)
        return alert

    def process_snapshot(self, db: Session, snapshot: HealthSnapshot) -> list[Alert]:
        created: list[Alert] = []
        asset = db.get(Asset, snapshot.asset_id)
        if asset is None:
            return created

        if snapshot.data_status == "scored" and snapshot.health_score is not None:
            if snapshot.health_score < 50:
                created.append(
                    self.group_alert(
                        db,
                        snapshot.asset_id,
                        "low-health-critical",
                        "Critical predicted asset health",
                        f"Health score is {snapshot.health_score} (Critical).",
                        "critical",
                    )
                )
            elif snapshot.health_score < 75:
                created.append(
                    self.group_alert(
                        db,
                        snapshot.asset_id,
                        "low-health-watch",
                        "Asset health requires watch",
                        f"Health score is {snapshot.health_score} (Watch).",
                        "high",
                    )
                )

        latest = db.scalar(
            select(SensorReading)
            .where(SensorReading.asset_id == snapshot.asset_id, SensorReading.is_valid.is_(True))
            .order_by(SensorReading.timestamp.desc())
        )
        if latest is not None:
            limits = SENSOR_LIMITS.get(asset.asset_type, SENSOR_LIMITS["pump"])
            values = {
                "temperature": latest.temperature,
                "vibration": latest.vibration,
                "pressure": latest.pressure,
                "power_draw": latest.power_draw,
            }
            for sensor, value in values.items():
                maximum = limits[sensor]
                if value > maximum:
                    created.append(
                        self.group_alert(
                            db,
                            snapshot.asset_id,
                            f"out-of-range-{sensor}",
                            f"{sensor.replace('_', ' ').title()} reading is too high",
                            f"Latest {sensor} reading is {value}, above the normal limit of {maximum}.",
                            "high",
                        )
                    )
        return created


alert_service = AlertService()
