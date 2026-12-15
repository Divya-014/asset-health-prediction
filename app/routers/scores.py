import json
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.tables import Asset, HealthSnapshot, User
from app.schemas.scoring import HealthScoreResponse, ScoreReason
from app.security import get_current_user
from app.services.scoring import scoring_service
from app.services.recommendations import recommendation_service


router = APIRouter(prefix="/assets/{asset_id}", tags=["scoring"])


@router.post("/score", response_model=HealthScoreResponse)
def calculate_score(
    asset_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> HealthScoreResponse:
    if db.get(Asset, asset_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Asset not found.")
    snapshot = scoring_service.score_asset(db, asset_id)
    return snapshot_response(asset_id, snapshot)


@router.get("/score", response_model=HealthScoreResponse)
def get_latest_score(
    asset_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> HealthScoreResponse:
    if db.get(Asset, asset_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Asset not found.")
    snapshot = db.scalar(
        select(HealthSnapshot)
        .where(HealthSnapshot.asset_id == asset_id)
        .order_by(HealthSnapshot.scored_at.desc())
    )
    if snapshot is None:
        snapshot = scoring_service.score_asset(db, asset_id)
    return snapshot_response(asset_id, snapshot)


@router.get("/recommendation")
def get_recommendation(
    asset_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    asset = db.get(Asset, asset_id)
    if asset is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Asset not found.")
    snapshot = db.scalar(
        select(HealthSnapshot)
        .where(HealthSnapshot.asset_id == asset_id)
        .order_by(HealthSnapshot.scored_at.desc())
    )
    if snapshot is None:
        snapshot = scoring_service.score_asset(db, asset_id)

    reasons = []
    if snapshot.top_reasons:
        reasons = json.loads(snapshot.top_reasons)
    recommendation = recommendation_service.recommend(
        asset.asset_type,
        snapshot.health_band or "Unknown",
        reasons,
    )
    return {
        "asset_id": asset_id,
        "health_band": snapshot.health_band,
        "recommendation": recommendation,
        "uses_template": recommendation_service.last_used_template,
    }


def snapshot_response(asset_id: str, snapshot: HealthSnapshot) -> HealthScoreResponse:
    reasons = []
    if snapshot.top_reasons:
        reasons = [ScoreReason(**item) for item in json.loads(snapshot.top_reasons)]
    return HealthScoreResponse(
        asset_id=asset_id,
        scored_at=snapshot.scored_at,
        data_status=snapshot.data_status,
        is_stale=snapshot.is_stale,
        health_score=round(snapshot.health_score) if snapshot.health_score is not None else None,
        failure_probability=snapshot.failure_probability,
        health_band=snapshot.health_band,
        rul_hours=snapshot.rul_hours,
        top_reasons=reasons,
    )
