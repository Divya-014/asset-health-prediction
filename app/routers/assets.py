from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.tables import Asset, MaintenanceHistory, User
from app.schemas.assets import (
    AssetCreate,
    AssetResponse,
    AssetUpdate,
    MaintenanceHistoryCreate,
    MaintenanceHistoryResponse,
)
from app.security import get_current_user, require_roles


router = APIRouter(prefix="/assets", tags=["assets"])
admin_only = require_roles("Admin")
maintenance_roles = require_roles("Admin", "Maintenance Manager", "Technician")


def find_asset(db: Session, asset_id: str) -> Asset:
    asset = db.get(Asset, asset_id)
    if asset is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Asset not found.")
    return asset


@router.post("", response_model=AssetResponse, status_code=status.HTTP_201_CREATED)
def create_asset(
    payload: AssetCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(admin_only),
) -> Asset:
    if payload.serial_number:
        existing = db.scalar(select(Asset).where(Asset.serial_number == payload.serial_number))
        if existing is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An asset already uses this serial number.",
            )

    asset = Asset(**payload.model_dump())
    db.add(asset)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An asset already uses this serial number.",
        )
    db.refresh(asset)
    return asset


@router.get("", response_model=list[AssetResponse])
def list_assets(
    active_only: bool = True,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[Asset]:
    query = select(Asset).order_by(Asset.name)
    if active_only:
        query = query.where(Asset.is_active.is_(True))
    return list(db.scalars(query).all())


@router.get("/{asset_id}", response_model=AssetResponse)
def get_asset(
    asset_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Asset:
    return find_asset(db, asset_id)


@router.patch("/{asset_id}", response_model=AssetResponse)
def update_asset(
    asset_id: str,
    payload: AssetUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(admin_only),
) -> Asset:
    asset = find_asset(db, asset_id)
    changes = payload.model_dump(exclude_unset=True)

    if "serial_number" in changes and changes["serial_number"]:
        existing = db.scalar(
            select(Asset).where(
                Asset.serial_number == changes["serial_number"],
                Asset.id != asset_id,
            )
        )
        if existing is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An asset already uses this serial number.",
            )

    for field, value in changes.items():
        setattr(asset, field, value)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An asset already uses this serial number.",
        )
    db.refresh(asset)
    return asset


@router.delete("/{asset_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_asset(
    asset_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(admin_only),
) -> None:
    asset = find_asset(db, asset_id)
    asset.is_active = False
    db.commit()


@router.get("/{asset_id}/maintenance", response_model=list[MaintenanceHistoryResponse])
def list_maintenance_history(
    asset_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[MaintenanceHistory]:
    find_asset(db, asset_id)
    query = (
        select(MaintenanceHistory)
        .where(MaintenanceHistory.asset_id == asset_id)
        .order_by(MaintenanceHistory.performed_at.desc())
    )
    return list(db.scalars(query).all())


@router.post(
    "/{asset_id}/maintenance",
    response_model=MaintenanceHistoryResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_maintenance_history(
    asset_id: str,
    payload: MaintenanceHistoryCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(maintenance_roles),
) -> MaintenanceHistory:
    find_asset(db, asset_id)
    record = MaintenanceHistory(asset_id=asset_id, **payload.model_dump(exclude_none=True))
    db.add(record)
    db.commit()
    db.refresh(record)
    return record
