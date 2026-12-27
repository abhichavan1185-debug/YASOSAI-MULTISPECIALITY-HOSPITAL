# Creates FICTIONAL development fixtures (users for every role, wards, doctors, catalogues). Requires DJANGO_DEBUG=True in .env.
Set-Location "$(Split-Path -Parent $PSScriptRoot)\backend"
.\venv\Scripts\Activate.ps1
python manage.py seed_demo
