<#
.SYNOPSIS
  One-click startup script for Student Cyber Shield (PostgreSQL + FastAPI Backend + React/Vite Frontend)
#>

$ErrorActionPreference = "Stop"
$Root = $PSScriptRoot

Write-Host "=== Student Cyber Shield: Starting Local Stack ===" -ForegroundColor Cyan

# 1. Ensure backend/.env exists
$BackendEnv = Join-Path $Root "backend\.env"
$EnvExample = Join-Path $Root ".env.example"
if (-not (Test-Path $BackendEnv)) {
    Copy-Item $EnvExample $BackendEnv
    Write-Host "[!] Created backend\.env from .env.example. Update DATABASE_URL / secrets as needed." -ForegroundColor Yellow
}

# 2. Start local PostgreSQL 18 cluster if initialized
$PgCtl = "C:\Program Files\PostgreSQL\18\bin\pg_ctl.exe"
$PgData = Join-Path $Root ".pgdata"
if ((Test-Path $PgCtl) -and (Test-Path "$PgData\PG_VERSION")) {
    Write-Host "[1/3] Starting local PostgreSQL (port 5433)..." -ForegroundColor Green
    & $PgCtl -D $PgData -l "$PgData\postgres.log" start | Out-Null
}

# 3. Start FastAPI Backend in new PowerShell window
Write-Host "[2/3] Launching FastAPI Backend (http://127.0.0.1:8000)..." -ForegroundColor Green
$BackendDir = Join-Path $Root "backend"
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$BackendDir'; .\.venv\Scripts\python.exe -m alembic upgrade head; .\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload"

# 4. Start Vite Frontend in new PowerShell window
Write-Host "[3/3] Launching React/Vite Frontend (http://127.0.0.1:5173)..." -ForegroundColor Green
$FrontendDir = Join-Path $Root "frontend"
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$FrontendDir'; npm run dev -- --host 127.0.0.1 --port 5173"

Start-Sleep -Seconds 3
Start-Process "http://127.0.0.1:5173"
Write-Host "All services launched! Open http://127.0.0.1:5173" -ForegroundColor Cyan
