@echo off
REM Local startup helper for Windows (SQLite + portable Node)
set ROOT=%~dp0
set PATH=%ROOT%tools\node;%PATH%
set PYTHONPATH=%ROOT%backend
set SCHEDULER_ENABLED=false

echo Starting backend on http://127.0.0.1:8000 ...
start "job-agent-api" cmd /k "cd /d %ROOT%backend && .venv\Scripts\python -m uvicorn main:app --host 127.0.0.1 --port 8000 --reload"

timeout /t 3 /nobreak >nul

echo Starting frontend on http://127.0.0.1:5173 ...
start "job-agent-ui" cmd /k "cd /d %ROOT%frontend && npm run dev"

echo.
echo Open http://127.0.0.1:5173
echo API docs http://127.0.0.1:8000/docs
echo Register a new account in the UI to begin.
