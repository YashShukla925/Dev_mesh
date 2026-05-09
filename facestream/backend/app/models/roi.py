"""
ROI (Region of Interest) ORM model.

Stores the axis-aligned minimal bounding box for each detected face frame.
"""

import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, String, Float, Integer, DateTime, Index
from sqlalchemy.dialects.postgresql import UUID

from app.core.database import Base


class ROIRecord(Base):
    __tablename__ = "roi_records"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id = Column(String(64), nullable=False, index=True)   # logical stream session
    frame_number = Column(Integer, nullable=False)

    # Bounding box – normalised [0,1] relative to frame size
    x = Column(Float, nullable=False)      # left edge
    y = Column(Float, nullable=False)      # top edge
    width = Column(Float, nullable=False)  # box width
    height = Column(Float, nullable=False) # box height

    # Absolute pixel coords (convenience)
    px_x = Column(Integer, nullable=True)
    px_y = Column(Integer, nullable=True)
    px_width = Column(Integer, nullable=True)
    px_height = Column(Integer, nullable=True)

    # Detection metadata
    confidence = Column(Float, nullable=True)
    frame_width = Column(Integer, nullable=True)
    frame_height = Column(Integer, nullable=True)

    captured_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    __table_args__ = (
        Index("ix_roi_session_frame", "session_id", "frame_number"),
    )

    def __repr__(self) -> str:
        return (
            f"<ROIRecord session={self.session_id} frame={self.frame_number} "
            f"box=({self.x:.3f},{self.y:.3f},{self.width:.3f},{self.height:.3f})>"
        )
