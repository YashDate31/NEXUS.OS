# NEXUS.OS Local Development Launcher (Windows PowerShell)
# Boots FastAPI backend + Vite frontend using .env (works with Neon/Upstash, WSL2, or Docker)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

if (-not (Test-Path ".env")) {
    Copy-Item ".env.example" ".env"
    Write-Host "[NEXUS.OS] Created .env from .env.example. Configure DATABASE_URL and REDIS_URL if using Neon/Upstash." -ForegroundColor Yellow
}

Write-Host "[NEXUS.OS] Applying database migrations..." -ForegroundColor Cyan
Push-Location "apps\api"
uv run alembic upgrade head
$migrateExit = $LASTEXITCODE
Pop-Location
if ($migrateExit -ne 0) {
    Write-Host "[NEXUS.OS] Database migration failed. Check DATABASE_URL in .env." -ForegroundColor Red
    exit $migrateExit
}

Write-Host "[NEXUS.OS] Starting API (port 8000) and Web UI (port 5173)..." -ForegroundColor Cyan
$apiProc = Start-Process -FilePath "powershell" -ArgumentList "-NoExit", "-Command", "Set-Location '$Root\apps\api'; uv run uvicorn nexus_api.main:app --reload --port 8000" -PassThru
$webProc = Start-Process -FilePath "powershell" -ArgumentList "-NoExit", "-Command", "Set-Location '$Root\apps\web'; npm.cmd run dev" -PassThru

Write-Host "[NEXUS.OS] Launched API (PID $($apiProc.Id)) and Web (PID $($webProc.Id))." -ForegroundColor Green
