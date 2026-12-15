import csv
import io
from datetime import datetime, timezone
from typing import Iterable

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.tables import Asset, SensorReading, User
from app.schemas.readings import SensorReadingCreate, SensorReadingResponse
from app.security import require_roles
from app.services.scoring import scoring_service


router = APIRouter(prefix="/assets/{asset_id}/readings", tags=["readings"])
reading_roles = require_roles("Admin", "Maintenance Manager", "Technician")


def normalize_timestamp(value: datetime) -> datetime:
    if value.tzinfo is not None:
        value = value.astimezone(timezone.utc).replace(tzinfo=None)
    return value


def find_asset(db: Session, asset_id: str) -> Asset:
    asset = db.get(Asset, asset_id)
    if asset is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Asset not found.")
    return asset


def validate_sensor_values(asset: Asset, payload: SensorReadingCreate) -> None:
    if asset.asset_type == "chiller" and payload.temperature < 0:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Negative temperature is impossible for a running chiller.",
        )

    limits = (
        ("temperature", payload.temperature, -80, 200),
        ("vibration", payload.vibration, 0, 100),
        ("pressure", payload.pressure, 0, 1000),
        ("power_draw", payload.power_draw, 0, 100000),
    )
    for name, value, minimum, maximum in limits:
        if value < minimum or value > maximum:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"{name} is outside the allowed range {minimum} to {maximum}.",
            )


def insert_readings(
    db: Session,
    asset: Asset,
    payloads: Iterable[SensorReadingCreate],
) -> tuple[int, int]:
    existing = set(
        db.scalars(
            select(SensorReading.timestamp).where(SensorReading.asset_id == asset.id)
        ).all()
    )
    by_timestamp: dict[datetime, SensorReadingCreate] = {}
    duplicate_count = 0

    for payload in payloads:
        payload.timestamp = normalize_timestamp(payload.timestamp)
        validate_sensor_values(asset, payload)
        if payload.timestamp in by_timestamp:
            duplicate_count += 1
            continue
        by_timestamp[payload.timestamp] = payload

    accepted = 0
    for timestamp, payload in by_timestamp.items():
        if timestamp in existing:
            duplicate_count += 1
            continue
        reading = SensorReading(asset_id=asset.id, is_valid=True, **payload.model_dump())
        db.add(reading)
        existing.add(timestamp)
        accepted += 1

    db.commit()
    scoring_service.score_asset(db, asset.id)
    return accepted, duplicate_count


@router.post("", response_model=SensorReadingResponse, status_code=status.HTTP_201_CREATED)
def create_reading(
    asset_id: str,
    payload: SensorReadingCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(reading_roles),
) -> SensorReading:
    asset = find_asset(db, asset_id)
    accepted, duplicates = insert_readings(db, asset, [payload])
    if accepted == 0:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A reading already exists for this asset and timestamp.",
        )

    timestamp = normalize_timestamp(payload.timestamp)
    reading = db.scalar(
        select(SensorReading).where(
            SensorReading.asset_id == asset_id,
            SensorReading.timestamp == timestamp,
        )
    )
    if reading is None:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Reading was not saved.")
    return reading


@router.post("/batch")
def create_reading_batch(
    asset_id: str,
    payloads: list[SensorReadingCreate],
    db: Session = Depends(get_db),
    current_user: User = Depends(reading_roles),
) -> dict:
    asset = find_asset(db, asset_id)
    accepted, duplicates = insert_readings(db, asset, payloads)
    return {
        "asset_id": asset_id,
        "accepted": accepted,
        "duplicates": duplicates,
        "rejected": 0,
    }


@router.post("/csv")
async def upload_readings_csv(
    asset_id: str,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(reading_roles),
) -> dict:
    asset = find_asset(db, asset_id)
    if not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Upload a CSV file.")

    try:
        text = (await file.read()).decode("utf-8-sig")
        rows = list(csv.DictReader(io.StringIO(text)))
    except UnicodeDecodeError:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="CSV must be UTF-8.")

    required = {"timestamp", "temperature", "vibration", "pressure", "power_draw"}
    if not rows or set(rows[0].keys()) < required:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="CSV requires timestamp, temperature, vibration, pressure, and power_draw columns.",
        )

    payloads: list[SensorReadingCreate] = []
    try:
        for row_number, row in enumerate(rows, start=2):
            timestamp_text = row["timestamp"].strip()
            if timestamp_text.endswith("Z"):
                timestamp_text = timestamp_text[:-1] + "+00:00"
            payloads.append(
                SensorReadingCreate(
                    timestamp=datetime.fromisoformat(timestamp_text),
                    temperature=float(row["temperature"]),
                    vibration=float(row["vibration"]),
                    pressure=float(row["pressure"]),
                    power_draw=float(row["power_draw"]),
                    runtime_hours=float(row["runtime_hours"]) if row.get("runtime_hours") else None,
                )
            )
    except (KeyError, TypeError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"CSV row {row_number} contains invalid sensor data: {exc}",
        )

    accepted, duplicates = insert_readings(db, asset, payloads)
    return {
        "asset_id": asset_id,
        "accepted": accepted,
        "duplicates": duplicates,
        "rejected": 0,
    }


@router.get("", response_model=list[SensorReadingResponse])
def list_readings(
    asset_id: str,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(reading_roles),
) -> list[SensorReading]:
    find_asset(db, asset_id)
    if limit < 1 or limit > 5000:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="limit must be between 1 and 5000.",
        )
    query = (
        select(SensorReading)
        .where(SensorReading.asset_id == asset_id)
        .order_by(SensorReading.timestamp.asc())
        .limit(limit)
    )
    return list(db.scalars(query).all())
