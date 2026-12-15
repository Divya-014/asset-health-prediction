from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


ASSET_TYPES = {"chiller", "pump", "generator", "ahu", "elevator"}


class AssetCreate(BaseModel):
    name: str = Field(min_length=2, max_length=255)
    asset_type: str = Field(max_length=64)
    location: str = Field(min_length=1, max_length=255)
    make: Optional[str] = Field(default=None, max_length=255)
    model: Optional[str] = Field(default=None, max_length=255)
    serial_number: Optional[str] = Field(default=None, max_length=255)
    install_date: Optional[date] = None

    @field_validator("name", "location")
    @classmethod
    def strip_required_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("This field cannot be empty.")
        return value

    @field_validator("asset_type")
    @classmethod
    def validate_asset_type(cls, value: str) -> str:
        value = value.strip().lower()
        if value not in ASSET_TYPES:
            raise ValueError("Asset type must be chiller, pump, generator, ahu, or elevator.")
        return value


class AssetUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=255)
    asset_type: Optional[str] = Field(default=None, max_length=64)
    location: Optional[str] = Field(default=None, min_length=1, max_length=255)
    make: Optional[str] = Field(default=None, max_length=255)
    model: Optional[str] = Field(default=None, max_length=255)
    serial_number: Optional[str] = Field(default=None, max_length=255)
    install_date: Optional[date] = None
    is_active: Optional[bool] = None

    @field_validator("name", "location")
    @classmethod
    def strip_optional_text(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return value
        value = value.strip()
        if not value:
            raise ValueError("This field cannot be empty.")
        return value

    @field_validator("asset_type")
    @classmethod
    def validate_asset_type(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return value
        value = value.strip().lower()
        if value not in ASSET_TYPES:
            raise ValueError("Asset type must be chiller, pump, generator, ahu, or elevator.")
        return value


class AssetResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    asset_type: str
    location: str
    make: Optional[str]
    model: Optional[str]
    serial_number: Optional[str]
    install_date: Optional[date]
    is_active: bool
    created_at: datetime


class MaintenanceHistoryCreate(BaseModel):
    work_done: str = Field(min_length=2, max_length=4000)
    performed_at: Optional[datetime] = None
    performed_by: Optional[str] = Field(default=None, max_length=255)
    notes: Optional[str] = Field(default=None, max_length=4000)

    @field_validator("work_done")
    @classmethod
    def strip_work_done(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Work done cannot be empty.")
        return value


class MaintenanceHistoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    asset_id: str
    work_order_id: Optional[str]
    performed_by: Optional[str]
    work_done: str
    performed_at: datetime
    notes: Optional[str]
