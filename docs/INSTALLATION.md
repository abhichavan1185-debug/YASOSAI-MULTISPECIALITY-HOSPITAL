# Installation

## 1. Prerequisites (Windows 10/11)
- Python 3.11+ (tick *Add to PATH*) — `python --version`
- Node.js 20+ — `node --version`
- PostgreSQL 14+ and make sure `psql` works in PowerShell (add `C:\Program Files\PostgreSQL\<ver>\bin` to PATH)
- VS Code (optional)

If PowerShell blocks scripts: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.

## 2. PostgreSQL
```powershell
.\scripts\setup-database.ps1
```
or manually (as the `postgres` user): edit and run `deployment/create_database.sql`. The role needs `CREATEDB` so `manage.py test` can build its temporary database.

## 3. Environment variables
```powershell
copy .env.example .env
```
Set at least `POSTGRES_PASSWORD`, `DJANGO_SECRET_KEY` (long random string), and optionally the `AI_*` values. `.env` is git-ignored; never commit it. The backend reads `.env` from the project root or `backend/`.

## 4. Backend
```powershell
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py check
python manage.py migrate
python manage.py createsuperuser          # real admin account, OR:
python manage.py seed_demo                # fictional dev fixtures (DJANGO_DEBUG=True only)
python manage.py runserver
```
Django admin: http://127.0.0.1:8000/admin/ · health: http://127.0.0.1:8000/api/health/

> A `createsuperuser` account has Django superuser rights and is treated as Super Administrator by the API. Create other users from *Administration → Users* in the UI.

## 5. Frontend
```powershell
cd frontend
npm install
npm run dev          # http://localhost:5173 (proxies /api to http://127.0.0.1:8000)
npm run build        # production bundle in frontend/dist
```
Set `VITE_API_URL` (see `frontend/.env.example`) if the API lives on another origin; then add that origin to `CORS_ALLOWED_ORIGINS`.

## 6. First-run checklist
1. Create departments, then doctors (a Doctor needs a user with the *Doctor* role) and their schedules.
2. Create wards and beds (with daily/nursing charges), lab tests + reference ranges, radiology studies, medicines + batches, service charges.
3. Add policy documents under *AI knowledge base* if you want policy Q&A.

## 7. Docker (untested here)
```powershell
copy .env.example .env   # set strong values
docker compose up --build   # UI on http://localhost:8080
```

## 8. Tests
```powershell
cd backend; python manage.py test --noinput
```

## Troubleshooting
| Symptom | Fix |
|---|---|
| `connection refused` / `password authentication failed` | Check PostgreSQL service is running and `.env` matches the DB user/password. |
| `permission denied to create database` when testing | `ALTER USER yasosai CREATEDB;` |
| `DJANGO_SECRET_KEY must be set` | Set it in `.env` or use `DJANGO_DEBUG=True` for local development only. |
| Login works but pages say "not available for your role" | Expected: sections are hidden when the role may not read them; use an admin account. |
| CORS errors | Add the UI origin to `CORS_ALLOWED_ORIGINS`. |
