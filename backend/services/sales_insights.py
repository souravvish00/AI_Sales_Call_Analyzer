# backend/services/sales_insights.py
"""Lightweight rule-based sales insights extraction."""
from __future__ import annotations

import re
from typing import Dict, List, Tuple

INTEREST_KEYWORDS = {
    "high": ["send details", "send proposal", "schedule", "demo", "sign up", "buy", "purchase", "contract"],
    "medium": ["interested", "consider", "evaluate", "look into", "follow up", "next step", "call back"],
    "low": ["maybe", "not sure", "later", "busy", "no budget", "no need", "not interested"],
}
OBJECTION_KEYWORDS = {
    "Pricing": ["price", "pricing", "cost", "expensive", "budget", "discount"],
    "Timing": ["later", "next quarter", "next month", "not now", "timing"],
    "Authority": ["manager", "boss", "team", "decision", "approve", "stakeholder"],
    "Need": ["don't need", "no need", "already have", "competitor", "alternative"],
    "Trust": ["not sure", "concern", "worry", "risk", "guarantee", "refund"],
}
NEXT_ACTION_PATTERNS = [
    r"i will send (?:the )?([a-z0-9 .\-]{3,80})",
    r"let'?s schedule (?:a )?([a-z0-9 .\-]{3,80})",
    r"follow up (?:on|with) ([a-z0-9 .\-]{3,80})",
    r"i'?ll (?:send|share) ([a-z0-9 .\-]{3,80})",
]

KEYWORD_BANK = [
    "price", "pricing", "demo", "budget", "contract", "renewal", "discount",
    "integration", "onboarding", "support", "training", "competitor", "features",
    "timeline", "decision", "procurement", "pilot", "trial", "subscription",
]


def _classify_interest(text: str) -> Tuple[str, int]:
    scores = {"high": 0, "medium": 0, "low": 0}
    for label, words in INTEREST_KEYWORDS.items():
        for w in words:
            if w in text:
                scores[label] += 1
    if not any(scores.values()):
        return "Unknown", 0
    best = max(scores, key=scores.get)
    order = ["low", "medium", "high"]
    return best.capitalize(), scores[best]


def _find_objections(text: str) -> List[str]:
    found = []
    for label, triggers in OBJECTION_KEYWORDS.items():
        if any(t in text for t in triggers):
            found.append(label)
    return found


def _next_action(text: str) -> str:
    for pattern in NEXT_ACTION_PATTERNS:
        match = re.search(pattern, text)
        if match:
            phrase = match.group(1).strip().rstrip(".,")
            return phrase[:120]
    return ""


def _extract_keywords(text: str) -> List[str]:
    tokens = re.findall(r"[a-z']+", text.lower())
    counts = {kw: tokens.count(kw) for kw in KEYWORD_BANK if kw in tokens}
    # Add any multi-word trigger that occurs.
    for triggers in INTEREST_KEYWORDS.values():
        for t in triggers:
            if t in text and t not in counts:
                counts[t] = 1
    sorted_kw = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
    return [kw for kw, _ in sorted_kw[:8]]


def extract_insights(transcript: str) -> Dict[str, object]:
    """Return a dictionary of sales insights derived from ``transcript``."""
    text = (transcript or "").lower()
    interest, score = _classify_interest(text)
    objections = _find_objections(text)
    next_action = _next_action(text)
    keywords = _extract_keywords(text)

    if score == 0 and not objections and not next_action:
        interest = "Unknown"

    return {
        "interest_level": interest,
        "interest_score": score,
        "objections": objections,
        "next_action": next_action,
        "keywords": keywords,
    }
