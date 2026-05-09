# FaceStream — Real-Time Face Detection System

Containerised full-stack application that captures a video feed, detects faces using **MediaPipe** (no OpenCV), draws axis-aligned minimal bounding boxes using **Pillow**, stores ROI records in **PostgreSQL**, and streams annotated video back to a React frontend.

---

## Architecture

```
Browser
  │
  ├── WebSocket (/api/v1/ws/{session}) ──► FastAPI backend
  │      JPEG frames                         │
  │                                          ├── MediaPipe FaceDetection
  │                                          │     └── DetectionResult (bbox, confidence)
  │                                          ├── Pillow ImageDraw → annotated JPEG
  │                                          ├── stream_manager (in-memory frame buffer)
  │                                          └── PostgreSQL (roi_records via asyncpg)
  │
  └── MJPEG stream (GET /api/v1/stream/{session}) ◄── Nginx proxy ◄── FastAPI StreamingResponse
      ROI JSON    (GET /api/v1/roi/{session})
```

See `architecture_diagram.png` for a full visual.

---

## Quick Start (5 minutes)

**Prerequisites**: Docker ≥ 24, Docker Compose v2

```bash
git clone <repo>
cd facestream

# Build and start all three containers
docker compose up --build

# Open the app
open http://localhost
```

That's it. The app will:
1. Start PostgreSQL and create the `roi_records` table automatically on first run.
2. Build and serve the React frontend via Nginx on port 80.
3. Start the FastAPI backend (reachable via nginx proxy at `/api/*`).

---

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `WS`   | `/api/v1/ws/{session_id}` | **Ingest** raw JPEG frames from browser camera |
| `GET`  | `/api/v1/stream/{session_id}` | **Serve** annotated MJPEG stream (`multipart/x-mixed-replace`) |
| `GET`  | `/api/v1/roi/{session_id}` | **List** ROI records for a session (paginated) |
| `GET`  | `/api/v1/roi/{session_id}/latest` | Most recent ROI record |
| `POST` | `/api/v1/upload/{session_id}` | REST fallback: POST raw JPEG body |
| `DELETE` | `/api/v1/roi/{session_id}` | Purge session ROI records |
| `GET`  | `/api/v1/health` | Liveness probe |

Interactive Swagger docs: `http://localhost/api/docs`

---

## Face Detection — No OpenCV

Detection pipeline (`backend/app/services/face_detection.py`):

1. **Decode** JPEG bytes → `PIL.Image` (Pillow)
2. **Convert** to `numpy.uint8` RGB array for MediaPipe
3. **Run** `mediapipe.FaceDetection` (short-range model, no OpenCV dependency)
4. **Extract** normalised bounding box + confidence score
5. **Draw** axis-aligned minimal bounding box using `PIL.ImageDraw.rectangle()` (no OpenCV)
6. **Re-encode** to JPEG with configurable quality

---

## Database Schema

```sql
CREATE TABLE roi_records (
    id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id   VARCHAR(64) NOT NULL,
    frame_number INTEGER NOT NULL,

    -- Normalised [0,1] bbox
    x            FLOAT NOT NULL,
    y            FLOAT NOT NULL,
    width        FLOAT NOT NULL,
    height       FLOAT NOT NULL,

    -- Absolute pixel coords (convenience)
    px_x         INTEGER,
    px_y         INTEGER,
    px_width     INTEGER,
    px_height    INTEGER,

    confidence   FLOAT,
    frame_width  INTEGER,
    frame_height INTEGER,
    captured_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX ix_roi_session_frame ON roi_records (session_id, frame_number);
```

---

## Running Tests

```bash
# From project root
docker compose run --rm backend pytest -v
```

Or locally (needs Python 3.11 + requirements):

```bash
cd backend
pip install -r requirements.txt
pytest -v
```

---

## Configuration

Environment variables (set in `docker-compose.yml` or `.env`):

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_URL` | `postgresql+asyncpg://...` | Async Postgres connection string |
| `DETECTION_CONFIDENCE` | `0.5` | MediaPipe min detection confidence |
| `FRAME_JPEG_QUALITY` | `80` | JPEG quality for streamed frames (1–95) |
| `ROI_BOX_COLOR` | `(0, 255, 0)` | RGB green bounding box colour |
| `ROI_BOX_THICKNESS` | `3` | Pixel thickness of bounding box |
| `CORS_ORIGINS` | `["http://localhost"]` | Allowed CORS origins |

---

## Project Structure

```
facestream/
├── docker-compose.yml
├── architecture_diagram.png
├── README.md
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── pytest.ini
│   └── app/
│       ├── main.py                    # FastAPI app, lifespan
│       ├── core/
│       │   ├── config.py              # Pydantic Settings
│       │   └── database.py            # Async SQLAlchemy engine
│       ├── models/
│       │   ├── roi.py                 # ROIRecord ORM model
│       │   └── schemas.py             # Pydantic response schemas
│       ├── services/
│       │   ├── face_detection.py      # MediaPipe + Pillow (no OpenCV)
│       │   ├── stream_manager.py      # In-memory MJPEG frame buffer
│       │   └── roi_service.py         # DB CRUD helpers
│       ├── api/routes/
│       │   ├── video.py               # WS ingest + MJPEG stream routes
│       │   ├── roi.py                 # ROI REST routes
│       │   └── health.py              # Health check
│       └── tests/
│           └── test_main.py           # Unit + integration tests
└── frontend/
    ├── Dockerfile
    ├── nginx.conf
    ├── package.json
    ├── public/index.html
    └── src/
        ├── index.js
        └── App.js                     # React: camera, WS, MJPEG, ROI table
```

---

## Design Decisions

- **MediaPipe over dlib/face_recognition**: lighter Docker image, no C++ build, GPU-optional.
- **Pillow for drawing**: satisfies the no-OpenCV requirement; handles JPEG I/O + `ImageDraw` cleanly.
- **MJPEG over WebRTC/HLS**: simple, stateless, native browser `<img>` support, no signalling server.
- **PostgreSQL over SQLite**: production-appropriate, supports concurrent async writes from multiple sessions.
- **asyncpg + SQLAlchemy 2.0**: fully async I/O; avoids blocking the event loop during DB writes.
- **In-memory stream buffer**: avoids disk I/O on the hot path; acceptable for single-instance deployment. For multi-instance, swap for Redis pub/sub.
- **Non-root Docker user**: basic security hardening out of the box.

---

## AI Collaboration

This project was scaffolded with Claude (Anthropic). All generated code was reviewed, the architecture decisions are reasoned through in this README, and tests were written to validate non-trivial logic. AI was used as a pair-programmer, not a replacement for engineering judgment.
