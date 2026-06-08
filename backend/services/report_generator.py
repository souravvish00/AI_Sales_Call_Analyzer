# backend/services/report_generator.py
"""PDF report generation using reportlab."""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict

from backend.utils.file_handler import REPORT_DIR, save_text
from backend.utils.logger import get_logger

logger = get_logger(__name__)


def _safe_list(value: Any) -> list:
    if value is None:
        return []
    if isinstance(value, list):
        return value
    if isinstance(value, str):
        try:
            data = json.loads(value)
            return data if isinstance(data, list) else []
        except json.JSONDecodeError:
            return [value]
    return []


def _paragraphs(value: Any) -> str:
    if not value:
        return "Not available"
    text = str(value)
    # Normalise bullet markers.
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not lines:
        return "Not available"
    if all(line.startswith(("-", "*", "\u2022")) for line in lines):
        return "\n".join(lines)
    return "\n".join(lines)


def generate_pdf_report(call: Dict[str, Any], analysis: Dict[str, Any], pdf_path: str | Path) -> Path:
    """Render a call analysis report to `pdf_path` and return that path."""
    try:
        from reportlab.lib.pagesizes import LETTER
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.lib.units import inch
        from reportlab.platypus import (
            Paragraph,
            SimpleDocTemplate,
            Spacer,
            Table,
            TableStyle,
        )
        from reportlab.lib import colors
    except Exception as exc:  # pragma: no cover - reportlab is a hard requirement
        logger.error("reportlab is required to build reports: %s", exc)
        raise

    target = Path(pdf_path)
    target.parent.mkdir(parents=True, exist_ok=True)

    doc = SimpleDocTemplate(
        str(target),
        pagesize=LETTER,
        leftMargin=0.7 * inch,
        rightMargin=0.7 * inch,
        topMargin=0.7 * inch,
        bottomMargin=0.7 * inch,
        title="AI Sales Call Report",
    )

    styles = getSampleStyleSheet()
    story = []
    story.append(Paragraph("AI Sales Call Report", styles["Title"]))
    story.append(
        Paragraph(
            f"Generated {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}",
            styles["Normal"],
        )
    )
    story.append(Spacer(1, 12))

    meta = [
        ["Call ID", call.get("id", "n/a")],
        ["File", call.get("filename", "n/a")],
        ["Status", call.get("status", "n/a")],
        ["Duration (s)", f"{call.get('duration_seconds') or 0:.1f}"],
    ]
    table = Table(meta, colWidths=[1.6 * inch, 4.5 * inch])
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#EEF2F7")),
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#CBD5E1")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(table)
    story.append(Spacer(1, 14))

    story.append(Paragraph("Sentiment", styles["Heading2"]))
    sentiment_table = Table(
        [
            ["Label", analysis.get("sentiment_label", "N/A")],
            ["Score", f"{analysis.get('sentiment_score') or 0:.2f}"],
        ],
        colWidths=[1.6 * inch, 4.5 * inch],
    )
    sentiment_table.setStyle(
        TableStyle(
            [
                ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#CBD5E1")),
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#F8FAFC")),
            ]
        )
    )
    story.append(sentiment_table)
    story.append(Spacer(1, 14))

    story.append(Paragraph("Sales Insights", styles["Heading2"]))
    insights = [
        ["Interest Level", analysis.get("interest_level", "Unknown")],
        ["Next Action", analysis.get("next_action") or "Not specified"],
        ["Objections", ", ".join(_safe_list(analysis.get("objections"))) or "None detected"],
        ["Keywords", ", ".join(_safe_list(analysis.get("keywords"))) or "None detected"],
    ]
    insights_table = Table(insights, colWidths=[1.6 * inch, 4.5 * inch])
    insights_table.setStyle(
        TableStyle(
            [
                ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#CBD5E1")),
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]
        )
    )
    story.append(insights_table)
    story.append(Spacer(1, 14))

    story.append(Paragraph("Summary", styles["Heading2"]))
    story.append(Paragraph(_paragraphs(analysis.get("summary")), styles["BodyText"]))
    story.append(Spacer(1, 14))

    story.append(Paragraph("Transcript", styles["Heading2"]))
    transcript_text = analysis.get("transcript") or "No transcript captured."
    for para in transcript_text.split("\n\n"):
        story.append(Paragraph(para.replace("\n", "<br/>"), styles["BodyText"]))
        story.append(Spacer(1, 6))

    doc.build(story)
    logger.info("Report generated at %s", target)
    return target


def write_text_report(call: Dict[str, Any], analysis: Dict[str, Any], target: str | Path) -> Path:
    """Write a plain-text fallback report (used if reportlab is unavailable)."""
    lines = [
        "AI Sales Call Report",
        f"Generated {datetime.utcnow().isoformat()}Z",
        "",
        f"Call ID: {call.get('id', 'n/a')}",
        f"File: {call.get('filename', 'n/a')}",
        f"Status: {call.get('status', 'n/a')}",
        f"Duration: {call.get('duration_seconds') or 0:.1f}s",
        "",
        f"Sentiment: {analysis.get('sentiment_label', 'N/A')} ({analysis.get('sentiment_score', 0):.2f})",
        f"Interest: {analysis.get('interest_level', 'Unknown')}",
        f"Next action: {analysis.get('next_action') or 'Not specified'}",
        f"Objections: {', '.join(_safe_list(analysis.get('objections'))) or 'None'}",
        f"Keywords: {', '.join(_safe_list(analysis.get('keywords'))) or 'None'}",
        "",
        "Summary:",
        analysis.get("summary") or "Not available",
        "",
        "Transcript:",
        analysis.get("transcript") or "No transcript captured.",
    ]
    return save_text("\n".join(lines), target)
