@echo off
title VoteDin Central LAN Server
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo [ERROR] Virtual environment .venv not found. Please run installation steps first.
    pause
    exit /b 1
)
echo Starting VoteDin Central Waitress Server...
".venv\Scripts\python.exe" server_launcher.py %*
pause
