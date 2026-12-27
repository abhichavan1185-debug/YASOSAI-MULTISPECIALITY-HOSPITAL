# Architecture

```
React SPA (Vite) ──HTTPS/JSON──▶ Django REST Framework ──ORM──▶ PostgreSQL
   │  JWT (access+refresh)            │  APIView classes, RoleAccessPermission
   │                                  ├── services (business rules, transactions)
   │                                  ├── ai_assistant (agent, tools, RAG, audit)
   │                                  └── reports (aggregations)
```

## Backend design
- **Class based everywhere**: models, `ModelSerializer` classes, `APIView` classes (`.as_view()` URLs), `ModelAdmin` classes registered with `admin.site.register()`, and service classes holding business rules. No `@api_view`, no `@admin.register`, no function-based API views.
- **`core`**: `ModelCollectionAPIView` / `ModelDetailAPIView` give every resource pagination, search (`?q=`), whitelisted field filters, ordering, audit logging, `IntegrityError`/`ProtectedError` → clean 4xx, and patient-scoping. Per-model classes are *explicit generated source files* (not runtime class factories) so they can be read, reviewed and edited.
- **Workflow endpoints** (`workflow_views.py` in each app) call **service classes** (`services.py`) that run inside `transaction.atomic()` with row locks (`select_for_update`) for beds, stock, invoices, OT rooms and counters.
- **State is protected from CRUD abuse**: fields such as invoice/admission/lab-order `status`, payment records, dispenses, stock ledger and bed history are read-only through the generic API and change only through workflow endpoints.
- **Authorisation on the server**: each view declares `read_roles / write_roles / delete_roles`; patients additionally see only their own rows (`patient_field`). `GET /api/meta/resources/` returns only resources the caller may read, and the UI builds its menu and forms from it.
- **Integrity in the database**: partial unique indexes (active doctor slot, one open admission per patient), check constraints (non-negative stock, positive payments), unique natural keys, indexes on common filters. Sequences (`core.Sequence`) give concurrency-safe identifiers.
- **Audit**: `AuditLog` records logins, create/update/delete, record reads, PDF/file downloads, report views and workflow actions with user and IP.

## Frontend design
React 18 + React Router, Context API (`AuthContext`, `ThemeContext`), `ResourceService` class over Axios with silent token refresh. A **metadata driven resource page** renders list/filter/sort/paginate/create/edit/delete for all 73 resources from the backend schema; bespoke pages exist for workflows (booking with live slots, bed board, OPD queue, invoice detail with payments, lab workbench, prescribing with allergy warnings, dispensing, stock control, reports with charts, AI chat). Light/dark themes, responsive sidebar, global patient search, notification bell.

## Security notes
- JWTs are kept in `localStorage` for simplicity. That exposes them to XSS; for production prefer httpOnly, SameSite cookies + CSRF protection, a strict CSP, and shorter token lifetimes.
- Login is throttled (`login` scope), refresh tokens rotate and are blacklisted on logout, password validators are on, secrets come from environment variables, `DEBUG=False` enables secure-cookie/HSTS/SSL-redirect settings.
- Uploaded files are never served from a public `/media/` route; downloads go through `/api/files/<kind>/<id>/` which re-applies role and patient scoping and is audited.
- PDF output escapes user text. The API never builds SQL from request data; filters are validated against model fields.
