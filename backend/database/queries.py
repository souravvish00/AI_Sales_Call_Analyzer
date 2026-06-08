# backend/database/queries.py
"""Reusable database queries for calls, analyses, and reports."""
from __future__ import annotations

import json
from datetime import datetime
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from .connection import SessionLocal
from .models import AnalysisResult, Call, Report


# ---------- Call helpers ----------

def create_call(call_id: str, filename: str, audio_path: str) -> Call:
    with SessionLocal() as db:
        call = Call(id=call_id, filename=filename, audio_path=audio_path, status="uploaded")
        db.add(call)
        db.commit()
        db.refresh(call)
        return call


def update_call_status(call_id: str, status: str) -> None:
    with SessionLocal() as db:
        call = db.get(Call, call_id)
        if call:
            call.status = status
            db.commit()


def get_call(call_id: str) -> Optional[Call]:
    with SessionLocal() as db:
        return db.get(Call, call_id)


def list_calls() -> List[Call]:
    with SessionLocal() as db:
        return db.query(Call).order_by(Call.created_at.desc()).all()


# ---------- Analysis helpers ----------

def _stringify_list(value: Any) -> Optional[str]:
    if value is None:
        return None
    if isinstance(value, str):
        return value
    return json.dumps(value, ensure_ascii=False)


def save_analysis(call_id: str, payload: Dict[str, Any]) -> AnalysisResult:
    with SessionLocal() as db:
        existing: Optional[AnalysisResult] = (
            db.query(AnalysisResult).filter(AnalysisResult.call_id == call_id).one_or_none()
        )
        if existing is None:
            existing = AnalysisResult(call_id=call_id)
            db.add(existing)
        existing.transcript = payload.get("transcript")
        existing.summary = payload.get("summary")
        existing.sentiment_label = payload.get("sentiment_label")
        existing.sentiment_score = payload.get("sentiment_score")
        existing.interest_level = payload.get("interest_level")
        existing.next_action = payload.get("next_action")
        existing.objections = _stringify_list(payload.get("objections"))
        existing.keywords = _stringify_list(payload.get("keywords"))
        db.commit()
        db.refresh(existing)
        return existing


def get_analysis(call_id: str) -> Optional[AnalysisResult]:
    with SessionLocal() as db:
        return (
            db.query(AnalysisResult).filter(AnalysisResult.call_id == call_id).one_or_none()
        )


# ---------- Report helpers ----------

def save_report(call_id: str, pdf_path: str) -> Report:
    with SessionLocal() as db:
        existing: Optional[Report] = db.query(Report).filter(Report.call_id == call_id).one_or_none()
        if existing is None:
            existing = Report(call_id=call_id, pdf_path=pdf_path)
            db.add(existing)
        else:
            existing.pdf_path = pdf_path
            existing.created_at = datetime.utcnow()
        db.commit()
        db.refresh(existing)
        return existing


def get_report(call_id: str) -> Optional[Report]:
    with SessionLocal() as db:
        return db.query(Report).filter(Report.call_id == call_id).one_or_none()
