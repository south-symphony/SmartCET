@echo off
title SmartCET Backend
cd /d "%~dp0"

echo ==============================================
echo   SmartCET - Launcher
echo ==============================================
echo.
echo   App URL : http://127.0.0.1:8000/
echo   Keep this window open while using the app.
echo   Press Ctrl+C to stop the backend.
echo.
echo Opening login page in 3 seconds ...
start "" powershell -NoProfile -WindowStyle Hidden -Command "Start-Sleep -Seconds 3; Start-Process 'http://127.0.0.1:8000/login.html'"

echo Starting backend ...
python -m uvicorn main:app --host 127.0.0.1 --port 8000

pause