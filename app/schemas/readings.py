from datetime import datetime
from math import isfinite
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class SensorReadingCreate(BaseModel):
    timestamp: datetime
    temperature: float
    vibration: float = Field(ge=0)
    pressure: float = Field(ge=0)
    power_draw: float = Field(ge=0)
    runtime_hours: Optional[float] = Field(default=None, ge=0)

    @field_validator("temperature", "vibration", "pressure", "power_draw", "runtime_hours")
    @classmethod
    def finite_numbers(cls, value: Optional[float]) -> Optional[float]:
        if value is not None and not isfinite(value):
            raise ValueError("Sensor values must be finite numbers.")
        return value


class SensorReadingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    asset_id: str
    timestamp: datetime
    temperature: float
    vibration: float
    pressure: float
    power_draw: float
    runtime_hours: Optional[float]
    is_valid: bool
