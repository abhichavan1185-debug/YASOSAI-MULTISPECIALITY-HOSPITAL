# Development status, known limitations and roadmap

## What was verified in the build environment
- `python manage.py check` – no issues; migrations apply cleanly on PostgreSQL 16.
- 48 automated backend tests pass against PostgreSQL (see README).
- `npm run build` succeeds (Vite production build).
- A cross-check confirmed every resource key used by the UI navigation/actions exists in the backend registry (73 resources) and all workflow URLs resolve.
- Live smoke test: login for several roles, role dashboards, AI chat (offline provider), slot lookup, role-filtered schema.

## NOT verified
- Interactive browser testing of the UI (layout, flows, dark theme, mobile). No frontend unit/e2e tests exist.
- Installation on Windows; Docker images/compose.
- External-LLM mode with a real provider; pgvector.
- Load/concurrency testing beyond row-lock design and unit tests; backups/restore; accessibility audit.
- Security review / penetration test; regulatory compliance (India DPDP Act, HIPAA, NABH, ABDM etc.).

## Known functional limitations
- **Billing:** no GST/tax engine, insurance/TPA, package pricing or credit notes. Advance deposits can be applied but not refunded as cash. Surgeries/OT are not auto-priced into IPD invoices (add manual lines or service charges). Invoice numbers are sequential per year-prefix only.
- **Pharmacy/inventory:** pharmacy batches and general inventory are separate ledgers (medicine purchasing is not tied to purchase orders). Editing a batch quantity directly bypasses the movement history (restricted to admin/pharmacist). Inventory "transfer" records location moves but quantities stay a single balance.
- **Clinical:** no ICD/SNOMED/drug-interaction databases (only a name-based allergy check), no clinical decision support, no DICOM viewer (radiology images are plain file attachments), nursing medication orders are not linked to prescriptions.
- **Radiology technician** uses the *Laboratory Technician* role (no separate role was specified).
- **HR:** attendance, leave and salary are record-keeping only (no payroll computation, leave balances or approvals chain).
- **Notifications** are in-app only (no SMS/e-mail/WhatsApp); stock/expiry alerts are computed on demand, not by scheduled jobs.
- **Accounts:** no self-service password reset by e-mail, no 2FA, no account lockout beyond rate limiting; audit log is not tamper-evident.
- **Scale/architecture:** single hospital (no multi-tenancy), no websockets (polling), RAG vectors stored as JSON.
- **UI:** list pages show the first 7 suitable fields; complex nested entry (e.g. multi-line purchase orders) uses separate pages/resources rather than a single wizard.

## Suggested roadmap
1. Browser/e2e tests (Playwright) and fixing UI issues found; accessibility pass.
2. Security hardening: httpOnly cookie auth, CSP, 2FA, password reset, lockout, secrets management, dependency scanning, pen-test.
3. Compliance work: consent capture, data retention/export/erasure, break-glass access, encrypted backups.
4. Billing depth: tax, insurance/TPA, packages, credit notes, accounting export.
5. Clinical depth: coded diagnoses, interaction checks, order sets, MAR linked to prescriptions, DICOM/PACS integration, FHIR/HL7 APIs.
6. Operations: scheduled jobs (expiry/stock alerts, reminders), SMS/e-mail, monitoring, CI/CD, load testing.
7. AI: evaluate with your provider, add pgvector, red-team prompt-injection and PHI-leak tests, per-hospital policy ingestion from files.
