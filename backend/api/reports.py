# backend/api/reports.py
"""Endpoints for PDF report generation and download."""
from __future__ import annotations

import json
from pathlib import Path

from fastapi import APIRouter, HTTPException, status
from fastapi.responses import FileResponse, JSONResponse

from backend.database import queries
from backend.services.report_generator import (
    generate_pdf_report,
    write_text_report,
)
from backend.utils.file_handler import REPORT_DIR
from backend.utils.logger import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/reports", tags=["reports"])


def _coerce_list(value) -> list:
    if not value:
        return []
    if isinstance(value, list):
        return value
    try:
        return json.loads(value)
    except json.JSONDecodeError:
        return [value]


def _build_payload(call_id: str) -> tuple[dict, dict]:
    call = queries.get_call(call_id)
    if not call:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Call not found")
    analysis = queries.get_analysis(call_id)
    if not analysis:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Analysis not ready. Run /analyze/{call_id} first.",
        )

    call_payload = {
        "id": call.id,
        "filename": call.filename,
        "status": call.status,
        "duration_seconds": call.duration_seconds,
        "created_at": call.created_at.isoformat() if call.created_at else None,
    }
    analysis_payload = {
        "transcript": analysis.transcript,
        "summary": analysis.summary,
        "sentiment_label": analysis.sentiment_label,
        "sentiment_score": analysis.sentiment_score,
        "interest_level": analysis.interest_level,
        "next_action": analysis.next_action,
        "objections": _coerce_list(analysis.objections),
        "keywords": _coerce_list(analysis.keywords),
    }
    return call_payload, analysis_payload


@router.post("/{call_id}", summary="Generate (or regenerate) a PDF report for a call")
async def create_report(call_id: str) -> JSONResponse:
    call_payload, analysis_payload = _build_payload(call_id)
    pdf_path = REPORT_DIR / f"{call_id}.pdf"
    txt_path = REPORT_DIR / f"{call_id}.txt"

    try:
        generate_pdf_report(call_payload, analysis_payload, pdf_path)
    except Exception as exc:
        logger.warning("Falling back to text report: %s", exc)
        write_text_report(call_payload, analysis_payload, txt_path)
        pdf_path = txt_path  # type: ignore[assignment]

    queries.save_report(call_id, str(pdf_path))
    return JSONResponse(
        status_code=status.HTTP_201_CREATED,
        content={
            "call_id": call_id,
            "report_path": str(pdf_path).replace("\\", "/"),
            "format": "pdf" if str(pdf_path).endswith(".pdf") else "txt",
        },
    )


@router.get("/{call_id}/download", summary="Download the latest report")
async def download_report(call_id: str):
    report = queries.get_report(call_id)
    if not report or not Path(report.pdf_path).exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No report on file. POST /reports/{call_id} first.",
        )
    media = "application/pdf" if report.pdf_path.endswith(".pdf") else "text/plain"
    return FileResponse(report.pdf_path, media_type=media, filename=Path(report.pdf_path).name)
