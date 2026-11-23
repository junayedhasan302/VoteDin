<#
.SYNOPSIS
    Configures Windows Defender Firewall to allow VoteDin LAN clients to connect
    to the central Waitress WSGI server on Private networks ONLY.
    Run this script in an elevated (Administrator) PowerShell prompt on the server PC.
#>
param(
    [int]$Port = 8000
)

Write-Host "Creating Windows Firewall inbound rule for VoteDin LAN Server (TCP Port $Port, Private Profile only)..." -ForegroundColor Cyan

New-NetFirewallRule `
    -DisplayName "VoteDin LAN Election Server (TCP $Port)" `
    -Direction Inbound `
    -Protocol TCP `
    -LocalPort $Port `
    -Action Allow `
    -Profile Private `
    -Description "Allows LAN client computers on the Private network to access VoteDin Waitress server."

Write-Host "Firewall rule added successfully. Do NOT expose this port to Public networks." -ForegroundColor Green
