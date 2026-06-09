"""File utility helpers."""
import os
import uuid
from pathlib import Path
from src.config import get_settings


def get_safe_upload_path(filename: str, subdir: str = "") -> Path:
    """Return a safe, absolute upload path for a given filename."""
    settings = get_settings()
    base = Path(settings.upload_dir).resolve()
    if subdir:
        base = base / subdir
    base.mkdir(parents=True, exist_ok=True)
    safe_name = f"{uuid.uuid4().hex}_{Path(filename).name}"
    return base / safe_name


def allowed_extension(filename: str) -> bool:
    allowed = {".json", ".csv", ".pdf", ".md", ".txt", ".png", ".jpg", ".jpeg", ".yaml", ".yml"}
    return Path(filename).suffix.lower() in allowed


def file_size_ok(size_bytes: int) -> bool:
    settings = get_settings()
    return size_bytes <= settings.max_upload_size_mb * 1024 * 1024
