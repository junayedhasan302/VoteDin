@echo off
title VoteDin LAN Client
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo [ERROR] Virtual environment .venv not found. Please run installation steps first.
    pause
    exit /b 1
)
if "%~1"=="" (
    echo Launching VoteDin LAN Client using VOTEDIN_LAN_SERVER_URL from .env...
    ".venv\Scripts\python.exe" client_launcher.py
) else (
    echo Launching VoteDin LAN Client connecting to %~1 ...
    ".venv\Scripts\python.exe" client_launcher.py --url "%~1"
)
