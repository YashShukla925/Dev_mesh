"""Application configuration via environment variables."""

from typing import List
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Database
    DATABASE_URL: str = "postgresql+asyncpg://facestream:facestream@db:5432/facestream"

    # CORS
    CORS_ORIGINS: List[str] = ["http://localhost:3000", "http://frontend:80", "http://localhost"]

    # Processing
    FRAME_JPEG_QUALITY: int = 80          # JPEG quality for streamed frames (1-95)
    DETECTION_CONFIDENCE: float = 0.5     # Mediapipe face detection min confidence
    ROI_BOX_COLOR: tuple = (0, 255, 0)    # RGB green bounding box
    ROI_BOX_THICKNESS: int = 3            # Pixel thickness of bounding box

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
