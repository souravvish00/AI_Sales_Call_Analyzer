# backend/services/speech_to_text.py
"""Speech-to-text transcription with lazy model loading and graceful fallback."""
from __future__ import annotations

import os
from pathlib import Path
from typing import List, Optional, Tuple

from backend.utils.logger import get_logger

logger = get_logger(__name__)

# Lazy-loaded model so the app boots even when faster-whisper is not installed.
_model = None
_model_error: Optional[str] = None

DEFAULT_MODEL_SIZE = os.getenv("WHISPER_MODEL", "base")
DEFAULT_DEVICE = os.getenv("WHISPER_DEVICE", "cpu")
DEFAULT_COMPUTE = os.getenv("WHISPER_COMPUTE", "int8")


def _load_model():
    """Load the faster-whisper model on first use."""
    global _model, _model_error
    if _model is not None or _model_error is not None:
        return _model

    try:
        from faster_whisper import WhisperModel  # type: ignore

        _model = WhisperModel(
            DEFAULT_MODEL_SIZE,
            device=DEFAULT_DEVICE,
            compute_type=DEFAULT_COMPUTE,
        )
        logger.info(
            "Loaded faster-whisper model=%s device=%s compute=%s",
            DEFAULT_MODEL_SIZE,
            DEFAULT_DEVICE,
            DEFAULT_COMPUTE,
        )
    except Exception as exc:  # pragma: no cover - depends on local env
        _model_error = str(exc)
        logger.warning("faster-whisper unavailable, using stub: %s", _model_error)
    return _model


def transcribe(audio_path: str) -> Tuple[str, float, List[dict]]:
    """Transcribe `audio_path` and return `(text, duration, segments)`.

    When the model is unavailable a stub response is returned so the rest of
    the pipeline can still demonstrate the workflow.
    """
    model = _load_model()
    if model is None:
        stub = (
            "Hello, this is a placeholder transcript. "
            "Configure faster-whisper or supply OPENAI_API_KEY for real transcriptions."
        )
        return stub, 0.0, [{"start": 0.0, "end": 0.0, "text": stub}]

    segments_iter, info = model.transcribe(audio_path, vad_filter=True)
    pieces: List[str] = []
    seg_records: List[dict] = []
    for seg in segments_iter:
        pieces.append(seg.text.strip())
        seg_records.append(
            {
                "start": float(seg.start or 0.0),
                "end": float(seg.end or 0.0),
                "text": seg.text.strip(),
            }
        )
    transcript = "\n".join(piece for piece in pieces if piece)
    duration = float(getattr(info, "duration", 0.0) or 0.0)
    return transcript, duration, seg_records
