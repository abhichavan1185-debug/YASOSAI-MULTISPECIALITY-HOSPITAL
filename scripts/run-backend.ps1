Set-Location "$(Split-Path -Parent $PSScriptRoot)\backend"
.\venv\Scripts\Activate.ps1
python manage.py runserver
