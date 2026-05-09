"""
ROI Routes
==========
GET /api/v1/roi/{session_id}        – list ROI records for a session
GET /api/v1/roi/{session_id}/latest – most recent ROI record
DELETE /api/v1/roi/{session_id}     – purge session ROI records
"""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.roi import ROIRecord
from app.models.schemas import ROIOut, ROIListResponse
from app.services.roi_service import list_roi

router = APIRouter()


@router.get(
    "/roi/{session_id}",
    response_model=ROIListResponse,
    summary="List ROI records for a session",
)
async def get_roi_list(
    session_id: str,
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
):
    items, total = await list_roi(db, session_id, limit, offset)
    return ROIListResponse(
        session_id=session_id,
        total=total,
        items=[ROIOut.model_validate(i) for i in items],
    )


@router.get(
    "/roi/{session_id}/latest",
    response_model=ROIOut,
    summary="Most recent ROI record for a session",
)
async def get_latest_roi(
    session_id: str,
    db: AsyncSession = Depends(get_db),
):
    from sqlalchemy import select
    row = await db.execute(
        select(ROIRecord)
        .where(ROIRecord.session_id == session_id)
        .order_by(ROIRecord.frame_number.desc())
        .limit(1)
    )
    record = row.scalars().first()
    if not record:
        raise HTTPException(status_code=404, detail="No ROI records found for session.")
    return ROIOut.model_validate(record)


@router.delete(
    "/roi/{session_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete all ROI records for a session",
)
async def delete_roi(session_id: str, db: AsyncSession = Depends(get_db)):
    await db.execute(delete(ROIRecord).where(ROIRecord.session_id == session_id))
