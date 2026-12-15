import json
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import shap
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models.tables import HealthSnapshot, SensorReading
from app.services.alerts import alert_service
from ml.features import make_features


PROJECT_ROOT = Path(__file__).resolve().parents[2]
PLAIN_LABELS = {
    "temperature": "Temperature trend",
    "vibration": "Vibration level",
    "pressure": "Pressure level",
    "power_draw": "Power consumption",
    "std": "Sensor instability",
    "slope": "Recent change",
    "mean": "Average level",
}


class ScoringService:
    """Loads the ML models once and creates health snapshots when readings arrive."""

    def __init__(self) -> None:
        with (PROJECT_ROOT / "models" / "model_metadata.json").open("r", encoding="utf-8") as file:
            self.metadata = json.load(file)
        self.feature_names = self.metadata["features"]
        self.failure_model = joblib.load(PROJECT_ROOT / "models" / "failure_model.joblib")
        self.rul_model = joblib.load(PROJECT_ROOT / "models" / "rul_model.joblib")
        self.explainer = shap.TreeExplainer(self.failure_model)

    def plain_label(self, feature_name: str) -> str:
        if "temperature" in feature_name:
            base = "Temperature trend"
        elif "vibration" in feature_name:
            base = "Vibration level"
        elif "pressure" in feature_name:
            base = "Pressure level"
        elif "power_draw" in feature_name:
            base = "Power consumption"
        else:
            base = "Sensor trend"

        if "std" in feature_name:
            base += " and instability"
        elif "slope" in feature_name:
            base += " change"
        return base

    def top_reasons(self, feature_row: pd.DataFrame) -> list[dict]:
        shap_output = self.explainer.shap_values(feature_row)
        values = np.asarray(shap_output)

        if values.ndim == 3:
            # Binary models can return (samples, features, classes).
            positive_class = values.shape[2] - 1
            impact_values = values[0, :, positive_class]
        elif values.ndim == 2:
            # Depending on the SHAP version, (samples, features) is used.
            impact_values = values[0]
        else:
            impact_values = values

        ranked = sorted(
            zip(self.feature_names, impact_values),
            key=lambda item: abs(float(item[1])),
            reverse=True,
        )[:3]
        return [
            {
                "feature": feature,
                "label": self.plain_label(feature),
                "impact": "increases failure risk" if float(value) > 0 else "decreases failure risk",
            }
            for feature, value in ranked
        ]

    def score_asset(self, db: Session, asset_id: str) -> HealthSnapshot:
        readings = list(
            db.scalars(
                select(SensorReading)
                .where(SensorReading.asset_id == asset_id, SensorReading.is_valid.is_(True))
                .order_by(SensorReading.timestamp.asc())
            ).all()
        )

        now = datetime.now(timezone.utc).replace(tzinfo=None)
        latest = readings[-1].timestamp if readings else None
        stale = latest is None or (now - latest).total_seconds() / 3600 > get_settings().stale_reading_hours

        if latest is None:
            return self.save_snapshot(
                db,
                asset_id,
                data_status="insufficient data",
                is_stale=True,
            )

        if stale:
            return self.save_snapshot(
                db,
                asset_id,
                data_status="stale",
                is_stale=True,
            )

        if len(readings) < 72:
            return self.save_snapshot(
                db,
                asset_id,
                data_status="insufficient data",
                is_stale=False,
            )

        raw = pd.DataFrame(
            [
                {
                    "asset_id": asset_id,
                    "hour": index,
                    "temperature": reading.temperature,
                    "vibration": reading.vibration,
                    "pressure": reading.pressure,
                    "power_draw": reading.power_draw,
                }
                for index, reading in enumerate(readings)
            ]
        )
        features = make_features(raw)
        if features.empty:
            return self.save_snapshot(
                db,
                asset_id,
                data_status="insufficient data",
                is_stale=False,
            )

        latest_features = features.iloc[-1:][self.feature_names]
        probability = float(self.failure_model.predict_proba(latest_features)[:, 1][0])
        health_score = round(100 * (1 - probability))
        if health_score >= 75:
            health_band = "Good"
        elif health_score >= 50:
            health_band = "Watch"
        else:
            health_band = "Critical"

        reasons = self.top_reasons(latest_features)
        rul_hours = None
        if health_band != "Good":
            rul_hours = round(float(self.rul_model.predict(latest_features)[0]), 1)

        return self.save_snapshot(
            db,
            asset_id,
            data_status="scored",
            is_stale=False,
            health_score=health_score,
            failure_probability=round(probability, 6),
            health_band=health_band,
            rul_hours=rul_hours,
            top_reasons=reasons,
        )

    def save_snapshot(
        self,
        db: Session,
        asset_id: str,
        data_status: str,
        is_stale: bool,
        health_score: float | None = None,
        failure_probability: float | None = None,
        health_band: str | None = None,
        rul_hours: float | None = None,
        top_reasons: list[dict] | None = None,
    ) -> HealthSnapshot:
        snapshot = HealthSnapshot(
            asset_id=asset_id,
            scored_at=datetime.utcnow(),
            health_score=health_score,
            failure_probability=failure_probability,
            health_band=health_band,
            rul_hours=rul_hours,
            top_reasons=json.dumps(top_reasons) if top_reasons else None,
            is_stale=is_stale,
            data_status=data_status,
        )
        db.add(snapshot)
        db.commit()
        db.refresh(snapshot)
        alert_service.process_snapshot(db, snapshot)
        return snapshot


scoring_service = ScoringService()
