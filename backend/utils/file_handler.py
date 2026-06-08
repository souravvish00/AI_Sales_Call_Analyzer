# backend/utils/file_handler.py
"""Filesystem helpers for uploaded audio and generated reports."""
from __future__ import annotations

import shutil
from pathlib import Path
from typing import BinaryIO

from .helpers import ensure_dir, safe_filename

UPLOAD_DIR = Path("data/uploads")
REPORT_DIR = Path("data/reports")
TRANSCRIPT_DIR = Path("data/transcripts")

for _d in (UPLOAD_DIR, REPORT_DIR, TRANSCRIPT_DIR):
    ensure_dir(_d)

ALLOWED_AUDIO_EXT = {".wav", ".mp3", ".m4a", ".mp4", ".ogg", ".flac", ".webm"}


def is_audio_file(filename: str) -> bool:
    return Path(filename).suffix.lower() in ALLOWED_AUDIO_EXT


def save_upload(file_obj: BinaryIO, original_name: str) -> Path:
    """Persist an uploaded audio file under a safe, unique name."""
    ensure_dir(UPLOAD_DIR)
    safe = safe_filename(original_name)
    target = UPLOAD_DIR / safe
    if target.exists():
        stem = target.stem
        suffix = target.suffix
        i = 1
        while target.exists():
            target = UPLOAD_DIR / f"{stem}_{i}{suffix}"
            i += 1
    with open(target, "wb") as out:
        shutil.copyfileobj(file_obj, out)
    return target


def save_text(content: str, target_path: str | Path) -> Path:
    """Write `content` to `target_path` and return the path."""
    target = Path(target_path)
    ensure_dir(target.parent)
    target.write_text(content, encoding="utf-8")
    return target


def delete_safely(path: str | Path) -> bool:
    p = Path(path)
    if p.exists() and p.is_file():
        p.unlink()
        return True
    return False
