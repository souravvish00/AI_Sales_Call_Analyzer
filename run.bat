@echo off
title AI Sales Call Analyzer

cd /d "%~dp0"

echo ======================================
echo AI SALES CALL ANALYZER STARTING
echo ======================================

if not exist ".venv" (
echo Creating Virtual Environment...
python -m venv .venv
)

call .venv\Scripts\activate.bat

python -m pip install --upgrade pip

if exist requirements.txt (
pip install -r requirements.txt
)

mkdir data 2>nul
mkdir data\uploads 2>nul
mkdir data\transcripts 2>nul
mkdir data\sentiment 2>nul
mkdir data\insights 2>nul
mkdir data\summaries 2>nul
mkdir reports 2>nul
mkdir logs 2>nul

if exist frontend\package.json (
echo Starting React Frontend...
start cmd /k "cd frontend && npm install && npm run dev"
)

echo Starting FastAPI Backend...

start cmd /k ".venv\Scripts\activate.bat && uvicorn app:app --reload"

timeout /t 3 >nul

start http://127.0.0.1:8000

pause
