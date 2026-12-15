from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.tables import Alert, Asset, HealthSnapshot, User, WorkOrder
from app.schemas.dashboard import AssetTrend, DashboardSummary
from app.security import get_current_user


router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("", response_model=DashboardSummary)
def dashboard_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> DashboardSummary:
    assets = list(db.scalars(select(Asset).where(Asset.is_active.is_(True))).all())

    counts = {"Good": 0, "Watch": 0, "Critical": 0}
    insufficient_data = 0
    stale = 0
    predicted_failures = 0

    for asset in assets:
        snapshot = db.scalar(
            select(HealthSnapshot)
            .where(HealthSnapshot.asset_id == asset.id)
            .order_by(HealthSnapshot.scored_at.desc())
        )
        if snapshot is None:
            insufficient_data += 1
        elif snapshot.is_stale:
            stale += 1
        elif snapshot.data_status == "insufficient data":
            insufficient_data += 1
        elif snapshot.health_band in counts:
            counts[snapshot.health_band] += 1

        if snapshot and snapshot.failure_probability is not None:
            if snapshot.failure_probability >= 0.5:
                predicted_failures += 1

    open_work_orders = len(
        db.scalars(select(WorkOrder).where(WorkOrder.status != "closed")).all()
    )
    open_alerts = len(db.scalars(select(Alert).where(Alert.status == "open")).all())

    return DashboardSummary(
        active_assets=len(assets),
        good=counts["Good"],
        watch=counts["Watch"],
        critical=counts["Critical"],
        insufficient_data=insufficient_data,
        stale=stale,
        open_work_orders=open_work_orders,
        predicted_failures=predicted_failures,
        open_alerts=open_alerts,
    )


@router.get("/trend", response_model=list[AssetTrend])
def asset_trends(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[AssetTrend]:
    assets = list(db.scalars(select(Asset).where(Asset.is_active.is_(True)).order_by(Asset.name)).all())
    result = []

    for asset in assets:
        snapshots = list(
            db.scalars(
                select(HealthSnapshot)
                .where(HealthSnapshot.asset_id == asset.id)
                .order_by(HealthSnapshot.scored_at.asc())
                .limit(30)
            ).all()
        )
        current = snapshots[-1] if snapshots else None
        trend = [
            {
                "scored_at": snapshot.scored_at.isoformat(),
                "health_score": snapshot.health_score,
                "health_band": snapshot.health_band,
            }
            for snapshot in snapshots
        ]
        result.append(
            AssetTrend(
                asset_id=asset.id,
                name=asset.name,
                asset_type=asset.asset_type,
                current_health_score=round(current.health_score) if current and current.health_score is not None else None,
                health_band=current.health_band if current else None,
                is_stale=current.is_stale if current else True,
                trend=trend,
            )
        )
    return result
