# backend/utils/helpers.py
"""Generic helper functions used across the app."""
from __future__ import annotations

import re
import uuid
from datetime import datetime
from pathlib import Path
from typing import Iterable

from .logger import get_logger

logger = get_logger(__name__)


def new_id(prefix: str = "id") -> str:
    """Generate a short unique id with a prefix."""
    return f"{prefix}_{uuid.uuid4().hex[:10]}"


def utc_now_iso() -> str:
    """Return current UTC time as an ISO 8601 string."""
    return datetime.utcnow().replace(microsecond=0).isoformat() + "Z"


_SAFE_NAME = re.compile(r"[^A-Za-z0-9._-]+")


def safe_filename(name: str) -> str:
    """Return a filesystem-safe version of `name`."""
    cleaned = _SAFE_NAME.sub("_", name.strip())
    return cleaned or "file"


def ensure_dir(path: str | Path) -> Path:
    """Make sure a directory exists and return it as a Path."""
    p = Path(path)
    p.mkdir(parents=True, exist_ok=True)
    return p


def chunk_text(text: str, max_chars: int = 4000) -> Iterable[str]:
    """Yield chunks of `text` no larger than `max_chars` characters."""
    if not text:
        return
    text = text.strip()
    for i in range(0, len(text), max_chars):
        yield text[i : i + max_chars]


def truncate(text: str, limit: int = 240) -> str:
    """Trim a string for previews, appending an ellipsis when cut."""
    if not text:
        return ""
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "\u2026"
