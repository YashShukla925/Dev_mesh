"""
Face Detection Service
======================
Detects faces using Google MediaPipe and draws axis-aligned minimal bounding
boxes WITHOUT using OpenCV.  Pillow is used for all image I/O and drawing.
"""

from __future__ import annotations

import io
import logging
from dataclasses import dataclass
from typing import Optional, Tuple

import mediapipe as mp
import numpy as np
from PIL import Image, ImageDraw

from app.core.config import settings

logger = logging.getLogger(__name__)

# Initialise mediapipe face detection once (module-level singleton)
_mp_face = mp.solutions.face_detection
_detector = _mp_face.FaceDetection(
    model_selection=0,               # 0 = short-range (<2 m), good for webcam
    min_detection_confidence=settings.DETECTION_CONFIDENCE,
)


@dataclass
class DetectionResult:
    detected: bool
    # Normalised [0,1]
    x: float = 0.0
    y: float = 0.0
    width: float = 0.0
    height: float = 0.0
    # Absolute pixels
    px_x: int = 0
    px_y: int = 0
    px_width: int = 0
    px_height: int = 0
    confidence: float = 0.0
    frame_width: int = 0
    frame_height: int = 0


def detect_and_annotate(jpeg_bytes: bytes) -> Tuple[bytes, DetectionResult]:
    """
    Accept a JPEG frame, run face detection, draw ROI box (no OpenCV),
    return annotated JPEG bytes and DetectionResult.
    """
    # ── Decode JPEG → PIL Image ──────────────────────────────────────────────
    image = Image.open(io.BytesIO(jpeg_bytes)).convert("RGB")
    frame_w, frame_h = image.size

    # ── MediaPipe expects uint8 RGB numpy array ──────────────────────────────
    rgb_array = np.array(image, dtype=np.uint8)
    mp_result = _detector.process(rgb_array)

    result = DetectionResult(detected=False, frame_width=frame_w, frame_height=frame_h)

    if mp_result.detections:
        # We assume a single face (spec requirement)
        detection = mp_result.detections[0]
        bbox = detection.location_data.relative_bounding_box
        score = detection.score[0] if detection.score else 0.0

        # Clamp normalised coords to [0, 1]
        nx = max(0.0, bbox.xmin)
        ny = max(0.0, bbox.ymin)
        nw = min(bbox.width, 1.0 - nx)
        nh = min(bbox.height, 1.0 - ny)

        # Absolute pixel coords
        px_x = int(nx * frame_w)
        px_y = int(ny * frame_h)
        px_w = int(nw * frame_w)
        px_h = int(nh * frame_h)

        result = DetectionResult(
            detected=True,
            x=nx, y=ny, width=nw, height=nh,
            px_x=px_x, px_y=px_y, px_width=px_w, px_height=px_h,
            confidence=float(score),
            frame_width=frame_w, frame_height=frame_h,
        )

        # ── Draw bounding box using Pillow only (no OpenCV) ─────────────────
        draw = ImageDraw.Draw(image)
        t = settings.ROI_BOX_THICKNESS
        r, g, b = settings.ROI_BOX_COLOR          # (0, 255, 0) green
        color = (r, g, b)

        # Draw axis-aligned minimal bounding box as a thick rectangle
        for i in range(t):
            draw.rectangle(
                [px_x - i, px_y - i, px_x + px_w + i, px_y + px_h + i],
                outline=color,
            )

        # Optional: confidence label
        label = f"{score:.0%}"
        draw.text((px_x + 4, px_y - 14), label, fill=color)

    # ── Re-encode to JPEG ────────────────────────────────────────────────────
    buf = io.BytesIO()
    image.save(buf, format="JPEG", quality=settings.FRAME_JPEG_QUALITY)
    return buf.getvalue(), result
