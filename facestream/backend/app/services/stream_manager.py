"""
Stream Manager
==============
Holds the most-recent annotated JPEG frame per session so that
the /stream endpoint can serve it as multipart/x-mixed-replace MJPEG.
"""

from __future__ import annotations

import asyncio
import logging
from collections import defaultdict
from typing import Dict, Optional

logger = logging.getLogger(__name__)

# session_id → latest annotated JPEG bytes
_frames: Dict[str, bytes] = {}
_events: Dict[str, asyncio.Event] = defaultdict(asyncio.Event)


def put_frame(session_id: str, jpeg: bytes) -> None:
    """Store latest frame and signal waiting consumers."""
    _frames[session_id] = jpeg
    _events[session_id].set()
    _events[session_id].clear()


def get_latest_frame(session_id: str) -> Optional[bytes]:
    return _frames.get(session_id)


async def frame_generator(session_id: str, timeout: float = 30.0):
    """
    Async generator that yields MJPEG boundary-delimited JPEG frames.
    Yields the last known frame immediately, then waits for new ones.
    """
    boundary = b"--frame\r\nContent-Type: image/jpeg\r\n\r\n"
    while True:
        frame = _frames.get(session_id)
        if frame:
            yield boundary + frame + b"\r\n"
        try:
            await asyncio.wait_for(_events[session_id].wait(), timeout=timeout)
        except asyncio.TimeoutError:
            logger.warning("Stream timeout for session %s", session_id)
            break


def clear_session(session_id: str) -> None:
    _frames.pop(session_id, None)
    _events.pop(session_id, None)
