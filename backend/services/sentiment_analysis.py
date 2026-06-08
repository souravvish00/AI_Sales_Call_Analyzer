# backend/services/sentiment_analysis.py
"""Sentiment analysis with a deterministic fallback."""
from __future__ import annotations

import re
from typing import Tuple

from backend.utils.logger import get_logger

logger = get_logger(__name__)

_classifier = None
_load_error: str | None = None

POSITIVE_WORDS = {
    "great", "excellent", "happy", "interested", "love", "perfect", "amazing",
    "yes", "agree", "awesome", "fantastic", "good", "appreciate", "thank",
}
NEGATIVE_WORDS = {
    "bad", "expensive", "no", "problem", "issue", "concern", "frustrated",
    "angry", "disappointed", "cancel", "refund", "slow", "broken", "hate",
}


def _load_classifier():
    global _classifier, _load_error
    if _classifier is not None or _load_error is not None:
        return _classifier
    try:
        from transformers import pipeline  # type: ignore

        _classifier = pipeline("sentiment-analysis")
        logger.info("Loaded HuggingFace sentiment pipeline.")
    except Exception as exc:  # pragma: no cover
        _load_error = str(exc)
        logger.warning("Sentiment model unavailable, using lexicon fallback: %s", _load_error)
    return _classifier


def _lexicon_score(text: str) -> Tuple[str, float]:
    tokens = re.findall(r"[a-z']+", text.lower())
    if not tokens:
        return "NEUTRAL", 0.5
    pos = sum(1 for t in tokens if t in POSITIVE_WORDS)
    neg = sum(1 for t in tokens if t in NEGATIVE_WORDS)
    total = max(pos + neg, 1)
    score = 0.5 + (pos - neg) / (2 * total)
    label = "POSITIVE" if pos > neg else "NEGATIVE" if neg > pos else "NEUTRAL"
    return label, round(min(max(score, 0.0), 1.0), 4)


def analyze_sentiment(text: str) -> dict:
    """Return `{label, score}` for `text`."""
    if not text or not text.strip():
        return {"label": "NEUTRAL", "score": 0.5}

    classifier = _load_classifier()
    if classifier is not None:
        try:
            # Truncate to stay within model limits.
            snippet = text[:1500]
            result = classifier(snippet)[0]
            label = str(result.get("label", "NEUTRAL")).upper()
            mapping = {"POS": "POSITIVE", "NEG": "NEGATIVE", "NEU": "NEUTRAL"}
            label = mapping.get(label[:3], label)
            return {"label": label, "score": float(result.get("score", 0.0))}
        except Exception as exc:  # pragma: no cover
            logger.warning("Sentiment pipeline failed, using fallback: %s", exc)

    label, score = _lexicon_score(text)
    return {"label": label, "score": score}
