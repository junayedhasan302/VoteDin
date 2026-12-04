@echo off
title VoteDin Browser Server (127.0.0.1:8000)
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo [ERROR] Virtual environment .venv not found. Please run installation steps first.
    pause
    exit /b 1
)
echo Starting VoteDin Django Browser Server on http://127.0.0.1:8000 ...
start "" http://127.0.0.1:8000
".venv\Scripts\python.exe" manage.py runserver 127.0.0.1:8000
pause
