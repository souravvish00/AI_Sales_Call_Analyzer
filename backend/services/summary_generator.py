# backend/services/summary_generator.py
"""LLM-backed call summarisation with a deterministic fallback."""
from __future__ import annotations

import os
from typing import Optional

from backend.utils.helpers import chunk_text, truncate
from backend.utils.logger import get_logger

logger = get_logger(__name__)

_client = None
_client_error: Optional[str] = None


def _get_client():
    global _client, _client_error
    if _client is not None or _client_error is not None:
        return _client
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        _client_error = "OPENAI_API_KEY not set"
        logger.info(_client_error)
        return None
    try:
        from openai import OpenAI  # type: ignore

        _client = OpenAI(api_key=api_key)
    except Exception as exc:  # pragma: no cover
        _client_error = str(exc)
        logger.warning("OpenAI client unavailable: %s", _client_error)
    return _client


def _heuristic_summary(transcript: str) -> str:
    cleaned = " ".join(transcript.split())
    if not cleaned:
        return "No transcript content was available to summarise."
    sentences = [s.strip() for s in cleaned.replace("?", ".").split(".") if s.strip()]
    if not sentences:
        return truncate(cleaned, 280)
    lead = sentences[0]
    body = " ".join(sentences[1:4])
    summary = f"Call opened with: {lead}. Key points: {body}." if body else f"Call opened with: {lead}."
    return truncate(summary, 480)


def generate_summary(transcript: str, model: str | None = None) -> str:
    """Return a short, business-friendly summary of `transcript`."""
    if not transcript or not transcript.strip():
        return "Empty transcript."

    client = _get_client()
    chosen_model = model or os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    if client is not None:
        try:
            chunks = list(chunk_text(transcript, 4000))
            summaries = []
            for chunk in chunks:
                prompt = (
                    "Summarise the following sales call excerpt in 3-5 short bullet points:\n\n"
                    f"{chunk}"
                )
                resp = client.chat.completions.create(
                    model=chosen_model,
                    messages=[{"role": "user", "content": prompt}],
                    temperature=0.3,
                )
                summaries.append((resp.choices[0].message.content or "").strip())
            return "\n".join(f"- {line}" for s in summaries for line in s.splitlines() if line.strip())
        except Exception as exc:  # pragma: no cover
            logger.warning("OpenAI summary failed, using heuristic: %s", exc)

    return _heuristic_summary(transcript)
