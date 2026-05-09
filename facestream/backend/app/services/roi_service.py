"""Database helpers for ROI records."""

from __future__ import annotations

from typing import List, Optional
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.roi import ROIRecord
from app.services.face_detection import DetectionResult


async def save_roi(
    db: AsyncSession,
    session_id: str,
    frame_number: int,
    result: DetectionResult,
) -> Optional[ROIRecord]:
    """Persist a detection result. Returns None if no face detected."""
    if not result.detected:
        return None

    record = ROIRecord(
        session_id=session_id,
        frame_number=frame_number,
        x=result.x,
        y=result.y,
        width=result.width,
        height=result.height,
        px_x=result.px_x,
        px_y=result.px_y,
        px_width=result.px_width,
        px_height=result.px_height,
        confidence=result.confidence,
        frame_width=result.frame_width,
        frame_height=result.frame_height,
    )
    db.add(record)
    await db.flush()
    return record


async def list_roi(
    db: AsyncSession,
    session_id: str,
    limit: int = 100,
    offset: int = 0,
) -> tuple[List[ROIRecord], int]:
    total_q = await db.execute(
        select(func.count()).select_from(ROIRecord).where(ROIRecord.session_id == session_id)
    )
    total = total_q.scalar_one()

    rows_q = await db.execute(
        select(ROIRecord)
        .where(ROIRecord.session_id == session_id)
        .order_by(ROIRecord.frame_number.asc())
        .offset(offset)
        .limit(limit)
    )
    rows = list(rows_q.scalars().all())
    return rows, total
