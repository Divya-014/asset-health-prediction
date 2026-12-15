from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class ScoreReason(BaseModel):
    feature: str
    label: str
    impact: str


class HealthScoreResponse(BaseModel):
    asset_id: str
    scored_at: datetime
    data_status: str
    is_stale: bool
    health_score: Optional[int]
    failure_probability: Optional[float]
    health_band: Optional[str]
    rul_hours: Optional[float]
    top_reasons: list[ScoreReason]
