@echo off
echo ===================================
echo    MedIntel Backend Launcher
echo ===================================
echo.

cd /d "%~dp0backend"

echo [1/3] Checking Python...
python --version
if errorlevel 1 (
    echo ERROR: Python not found. Install Python 3.11+
    pause
    exit /b 1
)

echo.
echo [2/3] Running seed (demo data)...
python -m app.seed

echo.
echo [3/3] Starting API server on http://localhost:8000
echo       API docs: http://localhost:8000/docs
echo.
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
