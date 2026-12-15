from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict


class AlertResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    asset_id: str
    issue_key: str
    title: str
    message: str
    severity: str
    status: str
    occurrence_count: int
    first_seen: datetime
    last_seen: datetime
