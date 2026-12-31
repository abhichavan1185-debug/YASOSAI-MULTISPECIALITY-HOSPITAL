# YASOSAI Multispeciality Hospital Management System

**Yasosai Multispeciality Hospital Management System** is a full-stack hospital administration solution designed to streamline patient management, doctor management, appointments, admissions, discharge processes, billing, wards, beds, and healthcare operational workflows.

---

## Architecture & Technology Stack

- **Frontend:** React 18, React Router v6, Axios, Lucide React, Recharts, Vite 5 (`frontend/`)
- **Backend:** Python 3.12, Django 5.1, Django REST Framework, SimpleJWT, ReportLab, WhiteNoise, Gunicorn (`backend/`)
- **Database:** PostgreSQL (`DATABASE_URL` for Supabase / Render PostgreSQL or `POSTGRES_*` for local development)
- **AI Assistant:** Role-gated tool-calling & RAG agent (`backend/ai_assistant/`, supporting OpenAI-compatible LLMs and deterministic offline fallback, plus multilingual Web Speech Voice UI for English, Hindi, Marathi, and Telugu)
- **Production Deployment Blueprint:**
  - **Frontend:** Cloudflare Pages (with SPA `_redirects` routing & `VITE_API_URL`)
  - **Backend:** Render Web Service (`render.yaml`, Gunicorn + WhiteNoise + `collectstatic`)
  - **Database:** Supabase PostgreSQL (`DATABASE_URL` with `sslmode=require`)

---

## Implemented Modules

| Domain | Modules & Features |
|---|---|
| **Administration & Security** | `accounts` (JWT auth, refresh rotation & blacklist, 12 role profiles, audit log), `departments`, `staff` (employee profiles, shifts, attendance, leave, salary records) |
| **Front Desk & Outpatient** | `patients` (registration, allergies, emergency contacts, medical history, secure documents), `doctors` (schedules, leave), `appointments` (slot lookup, double-booking guard, check-in, reschedule/cancel), `opd` (tokens, vitals, consultations, investigations) |
| **Inpatient & Wards (60 Beds)** | `wards` (5-ward 60-bed setup: General 20, Semi-Private 15, Private 10, ICU 10, Emergency 5; maintenance & cleaning workflows; ward reports), `admissions` (bed allocation, transfers, bed history), `nursing` (assignments, vitals, medication administration, care plans, notes) |
| **Discharge & PDF Summary** | `discharge` (multi-step initiate -> summary -> doctor approval -> billing clearance -> completion & bed release, plus ReportLab clinical Discharge Summary PDF generation & preview) |
| **Billing & Finance** | `billing` (service catalogue, GST/tax setup, OPD/IPD/pharmacy charge capture, itemized GST invoices, PDFs, partial payments, advance deposits, refunds, credit notes, insurance claims, financial reports) |
| **Diagnostics, Pharmacy & Stores** | `laboratory` (orders, samples, reference-range flagging, verification, PDF reports), `radiology` (orders, studies, reports, secure images), `pharmacy` (medicines, FEFO batch dispensing, allergy checks, returns), `inventory` (items, suppliers, purchase orders, GRN, stock ledger) |
| **Emergency, OT & Analytics** | `emergency` (triage, stabilization, admission conversion), `operation_theatre` (OT rooms, surgery scheduling & clash checks, checklists), `reports` (hospital KPIs & operational analytics), `notifications`, `ai_assistant` (live hospital tools, RAG knowledge documents & PDF indexing) |

---

## Project Layout

```text
├── backend/                 Django project (config/, core/, 22 domain apps, requirements.txt)
├── frontend/                React + Vite SPA (src/, public/_redirects, package.json)
├── ai-engine/               AI design & usage notes
├── deployment/              Dockerfiles, nginx config, PostgreSQL bootstrap SQL
├── docs/                    Architecture, database schema, API reference, roadmap
├── scripts/                 Windows PowerShell setup & run scripts
├── docker-compose.yml       Local container stack (PostgreSQL + Gunicorn + Nginx)
├── render.yaml              Render Web Service blueprint for backend
└── .env.example             Environment variable template
```

---

## Local Development Setup

### Prerequisites
- Python 3.11+
- Node.js 20+
- PostgreSQL 14+

### 1. Environment Variables
```powershell
copy .env.example .env
# Set POSTGRES_PASSWORD, DJANGO_SECRET_KEY, and optionally AI_API_KEY
```

### 2. Backend Setup
```powershell
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py check
python manage.py migrate
python manage.py setup_wards_60_beds
python manage.py createsuperuser
# Optional local demo fixtures (requires DJANGO_DEBUG=True):
# python manage.py seed_demo
python manage.py runserver
```
- Backend health check: `http://127.0.0.1:8000/api/health/`

### 3. Frontend Setup
```powershell
cd frontend
npm install
npm run dev
```
- Open `http://localhost:5173/` (Vite proxies `/api` requests to `http://127.0.0.1:8000`).

---

## Environment Variables

### Backend (`.env` / Render Environment)
| Variable | Purpose |
|---|---|
| `DJANGO_SECRET_KEY` | Cryptographic secret key (required when `DJANGO_DEBUG=False`) |
| `DJANGO_DEBUG` | `True` for local dev, `False` in production |
| `DJANGO_ALLOWED_HOSTS` | Comma-separated hostnames (e.g. `yasosai-hospital-api.onrender.com`) |
| `CORS_ALLOWED_ORIGINS` | Allowed frontend origins (e.g. `https://yasosai-multispeciality-hospital.pages.dev`) |
| `CSRF_TRUSTED_ORIGINS` | Trusted HTTPS origins for CSRF protection |
| `DJANGO_SECURE_SSL_REDIRECT` | `True` behind HTTPS proxy (`SECURE_PROXY_SSL_HEADER` enabled) |
| `DATABASE_URL` | PostgreSQL connection string (`postgresql://...?sslmode=require`) for Supabase/Render |
| `POSTGRES_*` | Alternative local connection vars (`POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST`, `POSTGRES_PORT`) |
| `AI_API_KEY` | Optional OpenAI-compatible API key (blank uses built-in deterministic fallback) |

### Frontend (`frontend/.env.example` / Cloudflare Pages Environment)
| Variable | Purpose |
|---|---|
| `VITE_API_URL` | Full HTTPS API base URL in production (e.g. `https://<backend-host>/api`); defaults to `/api` locally |

---

## Production Deployment (Free All-in-One Single URL or Split)

### Option A — All-in-One on Render (Frontend + Backend + PostgreSQL on ONE URL)
Your repo includes a multi-stage root `Dockerfile` and `render.yaml` Blueprint that deploy **PostgreSQL + Django API + React SPA on ONE platform and ONE HTTPS URL** (`https://<service>.onrender.com`):
1. Open **https://dashboard.render.com** → **New + → Blueprint** and connect `https://github.com/abhichavan1185-debug/YASOSAI-MULTISPECIALITY-HOSPITAL` (`main` branch).
2. Render automatically provisions the **Free PostgreSQL** database (`yasosai-hospital-db`) and the **Free Docker Web Service** (`yasosai-hospital`), injects `DATABASE_URL`, runs `migrate`, initializes the 60 beds (`setup_wards_60_beds`), and serves React + Django together.
3. Optional: set `DJANGO_SUPERUSER_USERNAME`, `DJANGO_SUPERUSER_EMAIL`, and `DJANGO_SUPERUSER_PASSWORD` in Render's Environment tab (when prompted during Blueprint setup) to auto-create your initial Admin account on first boot.

### Option B — Split Hosting (Cloudflare Pages + Render + Supabase)

1. **Database (Supabase PostgreSQL):**
   - Create a Supabase project and copy the **Session Pooler (IPv4)** PostgreSQL URI with `?sslmode=require`.
2. **Backend (Render Web Service via `render.yaml`):**
   - Connect `https://github.com/abhichavan1185-debug/YASOSAI-MULTISPECIALITY-HOSPITAL` in Render.
   - Root Directory: `backend`
   - Build Command: `pip install -r requirements.txt && DJANGO_DEBUG=True python manage.py collectstatic --noinput`
   - Start Command: `python manage.py migrate --noinput && gunicorn config.wsgi:application --bind 0.0.0.0:$PORT --workers 2 --timeout 120`
   - Configure `DATABASE_URL`, `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS`, `CSRF_TRUSTED_ORIGINS`, and `DJANGO_DEBUG=False`.
   - Verify `GET https://<your-render-service>.onrender.com/api/health/`.
3. **Frontend (Cloudflare Pages):**
   - Connect the GitHub repository in Cloudflare Pages.
   - Root Directory: `frontend`
   - Build Command: `npm run build`
   - Build Output Directory: `dist`
   - Environment Variable: `VITE_API_URL=https://<your-render-service>.onrender.com/api`
   - SPA routing is handled automatically via `frontend/public/_redirects`.

---

## API Documentation & Testing

- Full endpoint & schema docs: [docs/API_DOCUMENTATION.md](docs/API_DOCUMENTATION.md), [docs/DATABASE_SCHEMA.md](docs/DATABASE_SCHEMA.md), [docs/AI_ARCHITECTURE.md](docs/AI_ARCHITECTURE.md).
- Run backend checks & automated suite:
  ```powershell
  cd backend
  .\venv\Scripts\python.exe manage.py check
  .\venv\Scripts\python.exe manage.py test --noinput
  ```
- Run frontend production build:
  ```powershell
  cd frontend
  npm run build
  ```

---

## Links

- **GitHub Repository:** https://github.com/abhichavan1185-debug/YASOSAI-MULTISPECIALITY-HOSPITAL
