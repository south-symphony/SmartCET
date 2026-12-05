@echo off
title SmartCET Backend
cd /d "%~dp0"

echo ==============================================
echo   SmartCET - Launcher
echo ==============================================
echo.
echo   Backend URL : http://127.0.0.1:8000
echo   Keep this window open while using the app.
echo   Press Ctrl+C to stop the backend.
echo.
echo Opening login page ...
start "" "%~dp0frontend\login.html"

echo Starting backend ...
python -m uvicorn main:app --host 127.0.0.1 --port 8000

pause
