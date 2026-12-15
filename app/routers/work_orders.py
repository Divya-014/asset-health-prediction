from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.tables import Alert, Asset, MaintenanceHistory, User, WorkOrder
from app.schemas.work_orders import (
    WorkOrderAssign,
    WorkOrderComplete,
    WorkOrderCreate,
    WorkOrderResponse,
)
from app.security import require_roles


router = APIRouter(prefix="/work-orders", tags=["work-orders"])
management_roles = require_roles("Admin", "Maintenance Manager")
assigned_roles = require_roles("Admin", "Maintenance Manager", "Technician")


def find_work_order(db: Session, work_order_id: str) -> WorkOrder:
    work_order = db.get(WorkOrder, work_order_id)
    if work_order is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Work order not found.")
    return work_order


@router.post("", response_model=WorkOrderResponse, status_code=status.HTTP_201_CREATED)
def create_work_order(
    payload: WorkOrderCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(management_roles),
) -> WorkOrder:
    if db.get(Asset, payload.asset_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Asset not found.")
    if payload.alert_id and db.get(Alert, payload.alert_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Alert not found.")

    work_order = WorkOrder(**payload.model_dump())
    db.add(work_order)
    db.commit()
    db.refresh(work_order)
    return work_order


@router.get("", response_model=list[WorkOrderResponse])
def list_work_orders(
    status_filter: str | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(assigned_roles),
) -> list[WorkOrder]:
    query = select(WorkOrder).order_by(WorkOrder.created_at.desc())
    if status_filter:
        query = query.where(WorkOrder.status == status_filter)
    if current_user.role == "Technician":
        query = query.where(WorkOrder.technician_id == current_user.id)
    return list(db.scalars(query).all())


@router.get("/{work_order_id}", response_model=WorkOrderResponse)
def get_work_order(
    work_order_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(assigned_roles),
) -> WorkOrder:
    work_order = find_work_order(db, work_order_id)
    if current_user.role == "Technician" and work_order.technician_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="This work order is not assigned to you.")
    return work_order


@router.patch("/{work_order_id}/assign", response_model=WorkOrderResponse)
def assign_work_order(
    work_order_id: str,
    payload: WorkOrderAssign,
    db: Session = Depends(get_db),
    current_user: User = Depends(management_roles),
) -> WorkOrder:
    work_order = find_work_order(db, work_order_id)
    technician = db.get(User, payload.technician_id)
    if technician is None or not technician.is_active:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Technician not found.")
    if technician.role != "Technician":
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Work can only be assigned to a Technician.")
    if work_order.status == "closed":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="A closed work order cannot be reassigned.")

    work_order.technician_id = technician.id
    work_order.status = "assigned"
    db.commit()
    db.refresh(work_order)
    return work_order


@router.post("/{work_order_id}/complete", response_model=WorkOrderResponse)
def complete_work_order(
    work_order_id: str,
    payload: WorkOrderComplete,
    db: Session = Depends(get_db),
    current_user: User = Depends(assigned_roles),
) -> WorkOrder:
    work_order = find_work_order(db, work_order_id)
    if work_order.status == "closed":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Work order is already closed.")
    if current_user.role == "Technician" and work_order.technician_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="This work order is not assigned to you.")

    now = datetime.utcnow()
    work_order.work_done = payload.work_done
    work_order.status = "closed"
    work_order.completed_at = now

    history = MaintenanceHistory(
        asset_id=work_order.asset_id,
        work_order_id=work_order.id,
        performed_by=current_user.full_name,
        work_done=payload.work_done,
        performed_at=now,
        notes=payload.notes,
    )
    db.add(history)

    if work_order.alert_id:
        alert = db.get(Alert, work_order.alert_id)
        if alert is not None:
            alert.status = "closed"

    db.commit()
    db.refresh(work_order)
    return work_order
