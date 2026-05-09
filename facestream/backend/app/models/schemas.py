"""Pydantic request/response schemas."""

from __future__ import annotations
from datetime import datetime
from uuid import UUID
from typing import Optional, List

from pydantic import BaseModel, Field


class ROIOut(BaseModel):
    id: UUID
    session_id: str
    frame_number: int
    x: float
    y: float
    width: float
    height: float
    px_x: Optional[int]
    px_y: Optional[int]
    px_width: Optional[int]
    px_height: Optional[int]
    confidence: Optional[float]
    frame_width: Optional[int]
    frame_height: Optional[int]
    captured_at: datetime

    model_config = {"from_attributes": True}


class ROIListResponse(BaseModel):
    session_id: str
    total: int
    items: List[ROIOut]


class HealthResponse(BaseModel):
    status: str
    version: str = "1.0.0"
