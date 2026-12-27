$ErrorActionPreference = "Stop"
Set-Location "$(Split-Path -Parent $PSScriptRoot)\frontend"
npm install
Write-Host "Frontend ready. Start with: npm run dev" -ForegroundColor Green
