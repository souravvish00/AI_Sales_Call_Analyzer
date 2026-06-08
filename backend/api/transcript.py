# backend/api/transcript.py
"""Endpoints for inspecting transcripts."""
from __future__ import annotations

import json
from pathlib import Path

from fastapi import APIRouter, HTTPException, status
from fastapi.responses import FileResponse, JSONResponse

from backend.database import queries
from backend.services.speech_to_text import transcribe
from backend.utils.file_handler import TRANSCRIPT_DIR, save_text
from backend.utils.logger import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/transcript", tags=["transcript"])


@router.post("/{call_id}", summary="Generate (or refresh) a transcript for a call")
async def create_transcript(call_id: str) -> JSONResponse:
    call = queries.get_call(call_id)
    if not call:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Call not found")
    if not Path(call.audio_path).exists():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Audio file missing on disk: {call.audio_path}",
        )

    queries.update_call_status(call_id, "transcribing")
    text, duration, _segments = transcribe(call.audio_path)
    transcript_path = save_text(text, TRANSCRIPT_DIR / f"{call_id}.txt")
    queries.update_call_status(call_id, "transcribed")
    return JSONResponse(
        status_code=status.HTTP_201_CREATED,
        content={
            "call_id": call_id,
            "transcript": text,
            "duration_seconds": duration,
            "transcript_path": str(transcript_path).replace("\\", "/"),
        },
    )


@router.get("/{call_id}", summary="Fetch the latest transcript for a call")
async def get_transcript(call_id: str):
    call = queries.get_call(call_id)
    if not call:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Call not found")

    analysis = queries.get_analysis(call_id)
    if analysis and analysis.transcript:
        return {"call_id": call_id, "transcript": analysis.transcript}

    # Fall back to the on-disk transcript if the analysis hasn't been saved.
    path = TRANSCRIPT_DIR / f"{call_id}.txt"
    if path.exists():
        return {"call_id": call_id, "transcript": path.read_text(encoding="utf-8")}

    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="No transcript available. POST /transcript/{call_id} first.",
    )


@router.get("/{call_id}/download", summary="Download the transcript as a text file")
async def download_transcript(call_id: str):
    path = TRANSCRIPT_DIR / f"{call_id}.txt"
    if not path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No transcript file on disk. Generate it first.",
        )
    return FileResponse(path, media_type="text/plain", filename=f"{call_id}.txt")
