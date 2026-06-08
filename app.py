"""AI Sales Call Analyzer - FastAPI entry point.

Run locally:
    uvicorn app:app --reload
or use the included un.bat for a one-click setup.
"""
from __future__ import annotations

import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from backend.api.analysis import router as analysis_router
from backend.api.reports import router as reports_router
from backend.api.transcript import router as transcript_router
from backend.api.upload import router as upload_router
from backend.database.connection import init_db
from backend.utils.logger import get_logger

logger = get_logger("app")

# Load environment variables from a local .env file if python-dotenv is available.
try:
    from dotenv import load_dotenv

    load_dotenv()
except Exception:  # pragma: no cover
    pass

BASE_DIR = Path(__file__).resolve().parent
TEMPLATES_DIR = BASE_DIR / "frontend" / "templates"
STATIC_DIR = BASE_DIR / "frontend" / "static"

templates = Jinja2Templates(directory=str(TEMPLATES_DIR))


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    logger.info("AI Sales Call Analyzer started.")
    yield
    logger.info("AI Sales Call Analyzer shutting down.")


app = FastAPI(
    title="AI Sales Call Analyzer",
    version="1.0.0",
    summary="Upload a sales call, transcribe it, analyse sentiment, extract insights, and export a PDF report.",
    lifespan=lifespan,
)

# Static assets (CSS/JS) used by the templates.
if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

# API routers.
app.include_router(upload_router)
app.include_router(transcript_router)
app.include_router(analysis_router)
app.include_router(reports_router)


# ---------- Page routes ----------

@app.get("/", response_class=HTMLResponse, tags=["ui"])
def home(request: Request):
    return templates.TemplateResponse("index.html", {"request": request, "active": "home"})


@app.get("/upload", response_class=HTMLResponse, tags=["ui"])
def upload_page(request: Request):
    return templates.TemplateResponse("upload.html", {"request": request, "active": "upload"})


@app.get("/dashboard", response_class=HTMLResponse, tags=["ui"])
def dashboard_page(request: Request):
    return templates.TemplateResponse("dashboard.html", {"request": request, "active": "dashboard"})


@app.get("/report/{call_id}", response_class=HTMLResponse, tags=["ui"])
def report_page(call_id: str, request: Request):
    return templates.TemplateResponse(
        "report.html",
        {"request": request, "active": "report", "call_id": call_id},
    )


# ---------- Health & metadata ----------

@app.get("/api/health", tags=["meta"])
def health() -> dict:
    return {
        "status": "ok",
        "app": "AI Sales Call Analyzer",
        "version": app.version,
        "whisper_model": os.getenv("WHISPER_MODEL", "base"),
        "openai_key_set": bool(os.getenv("OPENAI_API_KEY")),
    }


@app.get("/api/calls", tags=["meta"])
def list_calls() -> dict:
    from backend.database import queries

    calls = queries.list_calls()
    return {
        "count": len(calls),
        "calls": [
            {
                "call_id": c.id,
                "filename": c.filename,
                "status": c.status,
                "duration_seconds": c.duration_seconds,
                "created_at": c.created_at.isoformat() if c.created_at else None,
            }
            for c in calls
        ],
    }


# Custom 404 that returns JSON for /api/* and falls through otherwise.
@app.exception_handler(404)
async def not_found_handler(request: Request, exc):  # noqa: D401
    if request.url.path.startswith("/api/") or request.url.path.startswith("/upload") \
            or request.url.path.startswith("/analyze") or request.url.path.startswith("/transcript") \
            or request.url.path.startswith("/reports"):
        return JSONResponse(status_code=404, content={"detail": str(exc.detail) if hasattr(exc, "detail") else "Not found"})
    return HTMLResponse("<h1>Not Found</h1><p>The page you requested does not exist.</p>", status_code=404)
