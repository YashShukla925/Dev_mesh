"""
Video Routes
============
POST /api/v1/ingest/{session_id}   – Accept raw JPEG/multipart frame upload
WS   /api/v1/ws/{session_id}       – WebSocket frame ingest (browser camera)
GET  /api/v1/stream/{session_id}   – Serve MJPEG stream
"""

from __future__ import annotations

import asyncio
import logging
import uuid
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect, status
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.services import face_detection, stream_manager
from app.services.roi_service import save_roi

logger = logging.getLogger(__name__)
router = APIRouter()

# Simple per-session frame counter (in-memory; acceptable for single-instance)
_frame_counters: dict[str, int] = {}


def _next_frame(session_id: str) -> int:
    _frame_counters[session_id] = _frame_counters.get(session_id, 0) + 1
    return _frame_counters[session_id]


# ── WebSocket ingest ─────────────────────────────────────────────────────────

@router.websocket("/ws/{session_id}")
async def websocket_ingest(websocket: WebSocket, session_id: str):
    """
    Browser sends raw JPEG bytes over WebSocket; server processes and
    stores annotated frame for the MJPEG stream.
    """
    await websocket.accept()
    logger.info("WS connected: session=%s", session_id)

    # We open a standalone DB session here (can't use FastAPI DI with WS)
    from app.core.database import AsyncSessionLocal
    async with AsyncSessionLocal() as db:
        try:
            while True:
                jpeg_bytes = await websocket.receive_bytes()
                frame_no = _next_frame(session_id)

                # Run CPU-bound detection in thread pool
                annotated, result = await asyncio.get_event_loop().run_in_executor(
                    None, face_detection.detect_and_annotate, jpeg_bytes
                )

                stream_manager.put_frame(session_id, annotated)

                # Persist ROI async
                await save_roi(db, session_id, frame_no, result)
                await db.commit()

                # Send detection metadata back to client
                await websocket.send_json({
                    "frame": frame_no,
                    "detected": result.detected,
                    "roi": {
                        "x": result.x, "y": result.y,
                        "w": result.width, "h": result.height,
                    } if result.detected else None,
                    "confidence": result.confidence if result.detected else None,
                })

        except WebSocketDisconnect:
            logger.info("WS disconnected: session=%s", session_id)
        except Exception as exc:
            logger.exception("WS error session=%s: %s", session_id, exc)
            await websocket.close(code=1011)


# ── HTTP frame ingest (REST fallback) ────────────────────────────────────────

@router.post(
    "/ingest/{session_id}",
    status_code=status.HTTP_200_OK,
    summary="POST a single JPEG frame for processing",
)
async def ingest_frame(
    session_id: str,
    db: AsyncSession = Depends(get_db),
):
    """
    Accept a raw JPEG body, run face detection, store ROI, buffer for stream.
    Clients should set Content-Type: image/jpeg.
    """
    from fastapi import Request
    raise HTTPException(
        status_code=501,
        detail="Use the /ingest-frame endpoint with request body.",
    )


@router.post(
    "/ingest-frame/{session_id}",
    status_code=200,
    summary="POST raw JPEG bytes",
)
async def ingest_frame_body(
    session_id: str,
    request,  # injected by FastAPI
    db: AsyncSession = Depends(get_db),
):
    from fastapi import Request
    pass  # see below


# Override with proper Request type
from fastapi import Request


@router.post("/upload/{session_id}", summary="Upload a JPEG frame (REST)")
async def upload_frame(
    session_id: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """
    REST endpoint: POST raw JPEG bytes (Content-Type: image/jpeg).
    Returns detection metadata JSON.
    """
    body = await request.body()
    if not body:
        raise HTTPException(status_code=400, detail="Empty request body.")

    frame_no = _next_frame(session_id)

    annotated, result = await asyncio.get_event_loop().run_in_executor(
        None, face_detection.detect_and_annotate, body
    )
    stream_manager.put_frame(session_id, annotated)
    await save_roi(db, session_id, frame_no, result)

    return {
        "session_id": session_id,
        "frame": frame_no,
        "detected": result.detected,
        "confidence": result.confidence if result.detected else None,
        "roi": {
            "x": result.x, "y": result.y,
            "width": result.width, "height": result.height,
            "px_x": result.px_x, "px_y": result.px_y,
            "px_width": result.px_width, "px_height": result.px_height,
        } if result.detected else None,
    }


# ── MJPEG stream ─────────────────────────────────────────────────────────────

@router.get("/stream/{session_id}", summary="Serve annotated MJPEG stream")
async def serve_stream(session_id: str):
    """
    Returns a multipart/x-mixed-replace MJPEG stream.
    Open in an <img src="…"> tag or consume with fetch().
    """
    return StreamingResponse(
        stream_manager.frame_generator(session_id),
        media_type="multipart/x-mixed-replace; boundary=frame",
        headers={"Cache-Control": "no-cache"},
    )
