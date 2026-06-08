# backend/api/analysis.py
"""Pipeline endpoint that turns an uploaded call into a full analysis."""
from __future__ import annotations

import json
from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, HTTPException, status
from fastapi.responses import JSONResponse

from backend.database import queries
from backend.services import (
    sales_insights,
    sentiment_analysis,
    speech_to_text,
    summary_generator,
)
from backend.utils.file_handler import TRANSCRIPT_DIR, save_text
from backend.utils.helpers import new_id
from backend.utils.logger import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/analyze", tags=["analysis"])


def _analysis_payload(call_id: str) -> dict:
    analysis = queries.get_analysis(call_id)
    if analysis is None:
        return {}
    return {
        "call_id": call_id,
        "transcript": analysis.transcript,
        "summary": analysis.summary,
        "sentiment_label": analysis.sentiment_label,
        "sentiment_score": analysis.sentiment_score,
        "interest_level": analysis.interest_level,
        "next_action": analysis.next_action,
        "objections": _coerce_list(analysis.objections),
        "keywords": _coerce_list(analysis.keywords),
        "created_at": analysis.created_at.isoformat() if analysis.created_at else None,
    }


def _coerce_list(value) -> list:
    if not value:
        return []
    if isinstance(value, list):
        return value
    try:
        return json.loads(value)
    except json.JSONDecodeError:
        return [value]


def _run_pipeline(call_id: str) -> None:
    call = queries.get_call(call_id)
    if not call:
        logger.error("Pipeline aborted, missing call %s", call_id)
        return

    try:
        queries.update_call_status(call_id, "transcribing")
        transcript, duration, _segments = speech_to_text.transcribe(call.audio_path)
        transcript_path = save_text(transcript, TRANSCRIPT_DIR / f"{call_id}.txt")
        queries.update_call_status(call_id, "analysing")

        summary = summary_generator.generate_summary(transcript)
        sentiment = sentiment_analysis.analyze_sentiment(transcript)
        insights = sales_insights.extract_insights(transcript)

        payload = {
            "transcript": transcript,
            "summary": summary,
            "sentiment_label": sentiment.get("label"),
            "sentiment_score": sentiment.get("score"),
            "interest_level": insights.get("interest_level"),
            "next_action": insights.get("next_action"),
            "objections": insights.get("objections", []),
            "keywords": insights.get("keywords", []),
        }
        queries.save_analysis(call_id, payload)

        # Persist duration and transcript path on the call record.
        with queries.SessionLocal() as db:
            db_call = db.get(queries.Call, call_id)
            if db_call:
                db_call.duration_seconds = duration or 0.0
                db_call.transcript_path = str(transcript_path)
                db_call.status = "completed"
                db.commit()
        logger.info("Pipeline complete for call %s", call_id)
    except Exception as exc:
        logger.exception("Pipeline failed for %s: %s", call_id, exc)
        queries.update_call_status(call_id, "failed")


@router.post("/{call_id}", summary="Run the full analysis pipeline for a call")
async def analyze_call(call_id: str, background_tasks: BackgroundTasks) -> JSONResponse:
    call = queries.get_call(call_id)
    if not call:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Call not found")
    if not Path(call.audio_path).exists():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Audio file missing on disk: {call.audio_path}",
        )

    background_tasks.add_task(_run_pipeline, call_id)
    return JSONResponse(
        status_code=status.HTTP_202_ACCEPTED,
        content={"status": "processing", "call_id": call_id},
    )


@router.get("/{call_id}", summary="Fetch analysis results for a call")
async def get_analysis(call_id: str) -> dict:
    if not queries.get_call(call_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Call not found")
    payload = _analysis_payload(call_id)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Analysis not ready. POST /analyze/{call_id} first.",
        )
    return payload


@router.post("/transcript/text", summary="Run the analysis pipeline on a raw text transcript")
async def analyze_text(payload: dict) -> dict:
    transcript = (payload or {}).get("transcript", "")
    if not transcript.strip():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="transcript is required")

    summary = summary_generator.generate_summary(transcript)
    sentiment = sentiment_analysis.analyze_sentiment(transcript)
    insights = sales_insights.extract_insights(transcript)

    return {
        "summary": summary,
        "sentiment_label": sentiment.get("label"),
        "sentiment_score": sentiment.get("score"),
        "interest_level": insights.get("interest_level"),
        "next_action": insights.get("next_action"),
        "objections": insights.get("objections", []),
        "keywords": insights.get("keywords", []),
    }
