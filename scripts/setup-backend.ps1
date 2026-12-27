# One-time backend setup (run from the project root).
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
if (-not (Test-Path "$root\.env")) { Copy-Item "$root\.env.example" "$root\.env"; Write-Host "Created .env - edit POSTGRES_PASSWORD and DJANGO_SECRET_KEY before continuing." -ForegroundColor Yellow; exit 1 }
Set-Location "$root\backend"
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python manage.py check
python manage.py migrate
Write-Host "Backend ready. Create an admin with: python manage.py createsuperuser  (or load dev fixtures: python manage.py seed_demo)" -ForegroundColor Green
