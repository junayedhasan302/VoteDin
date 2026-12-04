<#
.SYNOPSIS
    Builds the standalone Windows desktop executable (dist\VoteDin\VoteDin.exe)
    using PyInstaller so VoteDin can be opened with a single click on any Windows PC.
#>
$ErrorActionPreference = "Stop"
Set-Location (Split-Path -Parent $PSScriptRoot)

Write-Host "Collecting static files..." -ForegroundColor Cyan
.\.venv\Scripts\python.exe manage.py collectstatic --noinput

Write-Host "Building VoteDin.exe with PyInstaller..." -ForegroundColor Cyan
.\.venv\Scripts\pyinstaller.exe --noconfirm --clean VoteDin.spec

Write-Host "Build complete! Output: dist\VoteDin\VoteDin.exe" -ForegroundColor Green
