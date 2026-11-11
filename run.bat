@echo off
title FindMate Platform Launcher
echo ======================================================
echo    Starting FindMate Lost and Found Platform...
echo ======================================================
cd /d "%~dp0"

if exist "backend\venv\Scripts\python.exe" (
    "backend\venv\Scripts\python.exe" run.py
) else (
    python run.py
)

pause
