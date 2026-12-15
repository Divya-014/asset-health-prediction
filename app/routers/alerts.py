from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.tables import Alert, User
from app.schemas.alerts import AlertResponse
from app.security import get_current_user, require_roles


router = APIRouter(prefix="/alerts", tags=["alerts"])
management_roles = require_roles("Admin", "Maintenance Manager")


@router.get("", response_model=list[AlertResponse])
def list_alerts(
    open_only: bool = True,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[Alert]:
    query = select(Alert).order_by(Alert.last_seen.desc())
    if open_only:
        query = query.where(Alert.status == "open")
    return list(db.scalars(query).all())


@router.post("/{alert_id}/close", response_model=AlertResponse)
def close_alert(
    alert_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(management_roles),
) -> Alert:
    alert = db.get(Alert, alert_id)
    if alert is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Alert not found.")
    alert.status = "closed"
    db.commit()
    db.refresh(alert)
    return alert
