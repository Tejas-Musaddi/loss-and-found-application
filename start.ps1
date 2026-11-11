# FindMate Lost & Found Platform PowerShell Launcher
Set-Location $PSScriptRoot

$python = if (Test-Path "backend\venv\Scripts\python.exe") {
    "backend\venv\Scripts\python.exe"
} else {
    "python"
}

Write-Host "Starting FindMate Lost & Found with $python..." -ForegroundColor Cyan
& $python run.py
