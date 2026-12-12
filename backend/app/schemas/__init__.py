"""Pydantic request and response schemas for METROFLOW API."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class UserRegisterRequest(BaseModel):
    username: str = Field(min_length=3, max_length=64)
    email: str = Field(min_length=5, max_length=255)
    password: str = Field(min_length=6, max_length=128)
    role: str = Field(default="passenger", pattern="^(passenger|admin)$")


class UserLoginRequest(BaseModel):
    username: str
    password: str


class UserResponse(BaseModel):
    id: int
    username: str
    email: str
    role: str
    created_at: datetime


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


class StationOut(BaseModel):
    id: int
    station_code: str
    name: str
    latitude: float
    longitude: float
    is_interchange: bool
    has_rti_code: bool


class MetroLineOut(BaseModel):
    id: int
    line_code: str
    name: str
    color: str
    description: str | None = None


class OptimizationRunRequest(BaseModel):
    line_id: int
    scenario_name: str = Field(default="Optimized Schedule Scenario", min_length=3, max_length=150)
    train_capacity: int = Field(default=1200, ge=200, le=3000)
    target_load_factor: float = Field(default=0.75, gt=0.1, le=1.2)
    max_available_trains: int = Field(default=24, ge=2, le=100)
    min_headway_minutes: float = Field(default=3.0, ge=2.0, le=15.0)
    max_headway_minutes: float = Field(default=20.0, ge=5.0, le=60.0)
    include_slot_schedule: bool = True
    slot_duration_minutes: int = Field(default=5, ge=5, le=15)


class OptimizationRunSummary(BaseModel):
    id: int
    scenario_name: str
    status: str
    objective_value: float | None
    configuration: dict[str, Any]
    created_at: datetime
