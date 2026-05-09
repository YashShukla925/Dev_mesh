"""
Tests for face detection service and API routes.
Run with: pytest -v
"""

import io
import pytest
from unittest.mock import patch, MagicMock
from PIL import Image

from app.services.face_detection import detect_and_annotate, DetectionResult
from app.services import stream_manager


# ── Helpers ──────────────────────────────────────────────────────────────────

def make_jpeg(width=320, height=240, color=(100, 150, 200)) -> bytes:
    """Create a solid-colour JPEG in memory."""
    img = Image.new("RGB", (width, height), color)
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    return buf.getvalue()


# ── face_detection tests ─────────────────────────────────────────────────────

class TestDetectAndAnnotate:
    def test_returns_bytes_and_result_tuple(self):
        jpeg = make_jpeg()
        annotated, result = detect_and_annotate(jpeg)
        assert isinstance(annotated, bytes)
        assert isinstance(result, DetectionResult)

    def test_no_face_gives_not_detected(self):
        # Solid-colour image has no face
        jpeg = make_jpeg()
        _, result = detect_and_annotate(jpeg)
        assert result.detected is False

    def test_frame_dimensions_captured(self):
        jpeg = make_jpeg(width=640, height=480)
        _, result = detect_and_annotate(jpeg)
        assert result.frame_width == 640
        assert result.frame_height == 480

    def test_annotated_is_valid_jpeg(self):
        jpeg = make_jpeg()
        annotated, _ = detect_and_annotate(jpeg)
        img = Image.open(io.BytesIO(annotated))
        assert img.format == "JPEG"

    def test_detection_result_with_mocked_mediapipe(self):
        """Inject a fake detection to test bbox math without a real face."""
        # Build a mock detection that returns a bounding box
        mock_bbox = MagicMock()
        mock_bbox.xmin = 0.2
        mock_bbox.ymin = 0.1
        mock_bbox.width = 0.3
        mock_bbox.height = 0.4

        mock_detection = MagicMock()
        mock_detection.location_data.relative_bounding_box = mock_bbox
        mock_detection.score = [0.92]

        mock_result = MagicMock()
        mock_result.detections = [mock_detection]

        with patch("app.services.face_detection._detector") as mock_detector:
            mock_detector.process.return_value = mock_result
            jpeg = make_jpeg(width=100, height=100)
            annotated, result = detect_and_annotate(jpeg)

        assert result.detected is True
        assert abs(result.x - 0.2) < 1e-6
        assert result.px_x == 20   # 0.2 * 100
        assert result.px_y == 10
        assert result.px_width == 30
        assert result.px_height == 40
        assert abs(result.confidence - 0.92) < 1e-4


# ── stream_manager tests ─────────────────────────────────────────────────────

class TestStreamManager:
    def test_put_and_get_frame(self):
        stream_manager.put_frame("sess-1", b"FAKEJPEG")
        assert stream_manager.get_latest_frame("sess-1") == b"FAKEJPEG"

    def test_unknown_session_returns_none(self):
        assert stream_manager.get_latest_frame("nonexistent-xyz") is None

    def test_clear_session(self):
        stream_manager.put_frame("sess-clear", b"DATA")
        stream_manager.clear_session("sess-clear")
        assert stream_manager.get_latest_frame("sess-clear") is None

    @pytest.mark.asyncio
    async def test_frame_generator_yields_boundary(self):
        stream_manager.put_frame("sess-gen", b"\xff\xd8\xff")  # JPEG magic bytes
        frames = []
        async for chunk in stream_manager.frame_generator("sess-gen", timeout=0.05):
            frames.append(chunk)
            break  # take just one frame
        assert len(frames) == 1
        assert b"--frame" in frames[0]


# ── API integration tests (sync, no real DB) ─────────────────────────────────

@pytest.fixture
def client():
    """Create a test client with overridden DB dependency."""
    from fastapi.testclient import TestClient
    from app.main import app
    from app.core.database import get_db

    async def override_db():
        # Return a mock that accepts flush/commit without hitting Postgres
        db = MagicMock()
        db.flush = MagicMock(return_value=None)
        db.commit = MagicMock(return_value=None)
        db.add = MagicMock()
        yield db

    app.dependency_overrides[get_db] = override_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


class TestHealthEndpoint:
    def test_health_ok(self, client):
        r = client.get("/api/v1/health")
        assert r.status_code == 200
        assert r.json()["status"] == "ok"


class TestUploadEndpoint:
    def test_upload_no_face(self, client):
        jpeg = make_jpeg()
        r = client.post(
            "/api/v1/upload/test-session",
            content=jpeg,
            headers={"Content-Type": "image/jpeg"},
        )
        assert r.status_code == 200
        body = r.json()
        assert body["session_id"] == "test-session"
        assert "detected" in body

    def test_upload_empty_body_returns_400(self, client):
        r = client.post("/api/v1/upload/test-session", content=b"")
        assert r.status_code == 400
