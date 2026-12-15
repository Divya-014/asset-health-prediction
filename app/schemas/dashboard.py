from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class DashboardSummary(BaseModel):
    active_assets: int
    good: int
    watch: int
    critical: int
    insufficient_data: int
    stale: int
    open_work_orders: int
    predicted_failures: int
    open_alerts: int


class AssetTrend(BaseModel):
    asset_id: str
    name: str
    asset_type: str
    current_health_score: Optional[int]
    health_band: Optional[str]
    is_stale: bool
    trend: list[dict]
