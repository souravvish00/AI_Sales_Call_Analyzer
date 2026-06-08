# AI Sales Call Analyzer

FastAPI service that turns recorded sales calls into searchable insight: upload
an audio file, transcribe it with `faster-whisper`, run sentiment analysis,
extract sales-specific insights (interest level, objections, next action,
keywords), and export a PDF report.

The project is designed to be usable out of the box. When `OPENAI_API_KEY` or
`faster-whisper` are not installed the app gracefully falls back to local
heuristics so the workflow still works.

## Quick start (Windows)

1. Double-click `run.bat`. It will:
   - create / activate a virtual environment in `.venv`
   - install the requirements
   - initialise the SQLite database
   - start Uvicorn on `http://127.0.0.1:8000`
2. Open the printed URL in your browser and use the upload page.

## Manual setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirement.txt
uvicorn app:app --reload
```

Then visit `http://127.0.0.1:8000/` for the overview page, or the OpenAPI docs
at `http://127.0.0.1:8000/docs`.

## API surface

| Method | Path                          | Purpose                                      |
| ------ | ----------------------------- | -------------------------------------------- |
| POST   | `/upload/`                    | Upload an audio file (multipart `file`).     |
| GET    | `/upload/`                    | List all uploaded calls.                     |
| POST   | `/transcript/{call_id}`       | Generate (or refresh) the transcript.        |
| GET    | `/transcript/{call_id}`       | Read the latest transcript.                  |
| POST   | `/analyze/{call_id}`          | Run the full analysis pipeline in background.|
| GET    | `/analyze/{call_id}`          | Read the analysis result.                    |
| POST   | `/analyze/transcript/text`    | Analyse a raw text transcript synchronously. |
| POST   | `/reports/{call_id}`          | Generate the PDF report.                     |
| GET    | `/reports/{call_id}/download` | Download the report.                         |
| GET    | `/api/calls`                  | List stored calls.                           |
| GET    | `/api/health`                 | Service health and runtime info.             |

## Configuration

Copy `.env.example` to `.env` and adjust the values you want to override:

- `OPENAI_API_KEY` / `OPENAI_MODEL` enable higher-quality summarisation.
- `WHISPER_MODEL` / `WHISPER_DEVICE` / `WHISPER_COMPUTE` configure the
  faster-whisper model.
- `DATABASE_URL` defaults to `sqlite:///data/app.db` but can point at any
  SQLAlchemy-compatible database.

## Project layout

```
app.py                       # FastAPI entry point
run.bat                      # One-click setup + launch (Windows)
requirement.txt              # Python dependencies
.env.example                 # Environment variable template
backend/
  api/                       # FastAPI routers (upload, transcript, analysis, reports)
  database/                  # SQLAlchemy engine, models, and query helpers
  services/                  # Speech-to-text, sentiment, insights, summary, reports
  utils/                     # Logger, file_handler, helpers
frontend/
  templates/                 # Jinja2 templates for the UI
  static/                    # CSS and JavaScript
test/                        # Pytest suites
data/                        # Runtime artifacts (uploads, transcripts, reports, db)
```
