$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $PSScriptRoot
$backendRoot = Join-Path $projectRoot "backend"
$frontendRoot = Join-Path $projectRoot "frontend"
$python = Join-Path $backendRoot "venv\Scripts\python.exe"

if (-not (Test-Path $python)) {
    throw "Backend virtual environment not found. Run .\scripts\setup-backend.ps1 first."
}
if (-not (Test-Path (Join-Path $frontendRoot "node_modules"))) {
    throw "Frontend dependencies not found. Run .\scripts\setup-frontend.ps1 first."
}

$backendCommand = "Set-Location -LiteralPath '$backendRoot'; & '$python' manage.py runserver 127.0.0.1:8000"
$frontendCommand = "Set-Location -LiteralPath '$frontendRoot'; npm run dev -- --host 127.0.0.1"

Start-Process -FilePath "powershell.exe" -ArgumentList @("-NoExit", "-Command", $backendCommand)
Start-Process -FilePath "powershell.exe" -ArgumentList @("-NoExit", "-Command", $frontendCommand)

Write-Host "Frontend: http://localhost:5173"
Write-Host "Django API: http://127.0.0.1:8000/api/"
