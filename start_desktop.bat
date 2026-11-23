@echo off
title VoteDin Desktop Application
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo [ERROR] Virtual environment .venv not found. Please run installation steps first.
    pause
    exit /b 1
)
echo Launching VoteDin Local Desktop Window...
".venv\Scripts\python.exe" desktop_launcher.py %*
