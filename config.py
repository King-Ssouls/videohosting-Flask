import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "frame-local-development-key-change-me")
    DATABASE = Path(os.getenv("DATABASE_PATH", str(BASE_DIR / "frame.sqlite3")))
    UPLOAD_FOLDER = Path(os.getenv("UPLOAD_FOLDER", str(BASE_DIR / "media" / "videos")))
    MAX_CONTENT_LENGTH = 100 * 1024 * 1024
