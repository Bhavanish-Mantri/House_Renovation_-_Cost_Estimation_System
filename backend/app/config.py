import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent
STORAGE_DIR = BASE_DIR / "storage"
UPLOADS_DIR = STORAGE_DIR / "uploads"
MASKS_DIR = STORAGE_DIR / "masks"
PREVIEWS_DIR = STORAGE_DIR / "previews"
REPORTS_DIR = STORAGE_DIR / "reports"
PROJECTS_DIR = STORAGE_DIR / "projects"

for _d in (UPLOADS_DIR, MASKS_DIR, PREVIEWS_DIR, REPORTS_DIR, PROJECTS_DIR):
    _d.mkdir(parents=True, exist_ok=True)

CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",")
    if origin.strip()
]

MAX_UPLOAD_SIZE_MB = int(os.getenv("MAX_UPLOAD_SIZE_MB", "15"))
MAX_UPLOAD_SIZE_BYTES = MAX_UPLOAD_SIZE_MB * 1024 * 1024
ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp"}
MIN_IMAGE_WIDTH = 320
MIN_IMAGE_HEIGHT = 240
