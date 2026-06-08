# backend/api/upload.py
"""Audio upload endpoint."""
from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile, status
from fastapi.responses import JSONResponse

from backend.database import queries
from backend.utils.file_handler import is_audio_file, save_upload
from backend.utils.helpers import new_id
from backend.utils.logger import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/upload", tags=["upload"])


@router.post("/", summary="Upload a sales call audio file")
async def upload_audio(file: UploadFile = File(...)) -> JSONResponse:
    if not file or not file.filename:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No file provided")

    if not is_audio_file(file.filename):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type for {file.filename}. Allowed: wav, mp3, m4a, mp4, ogg, flac, webm",
        )

    saved_path = save_upload(file.file, file.filename)
    call_id = new_id(prefix="call")
    call = queries.create_call(call_id=call_id, filename=file.filename, audio_path=str(saved_path))

    logger.info("Uploaded %s -> %s (id=%s)", file.filename, saved_path, call.id)

    return JSONResponse(
        status_code=status.HTTP_201_CREATED,
        content={
            "status": "success",
            "call_id": call.id,
            "filename": call.filename,
            "audio_path": str(saved_path).replace("\\", "/"),
        },
    )


@router.get("/", summary="List uploaded audio files")
async def list_uploads() -> dict:
    uploads = queries.list_calls()
    return {
        "count": len(uploads),
        "uploads": [
            {
                "call_id": c.id,
                "filename": c.filename,
                "status": c.status,
                "created_at": c.created_at.isoformat() if c.created_at else None,
                "size_bytes": Path(c.audio_path).stat().st_size if Path(c.audio_path).exists() else 0,
            }
            for c in uploads
        ],
    }
