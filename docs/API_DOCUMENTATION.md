# API documentation

Base URL: `/api/`. All endpoints (except login/refresh/health) need `Authorization: Bearer <access token>`.

## Authentication

| Method | Path | Description |
|---|---|---|
| POST | `/auth/login/` | `{username,password}` → `{access,refresh,user}` (rate limited) |
| POST | `/auth/refresh/` | `{refresh}` → new tokens (rotation + blacklist) |
| POST | `/auth/logout/` | blacklists the refresh token |
| GET/PATCH | `/auth/me/` | current user / update own profile |
| POST | `/auth/change-password/` | `{old_password,new_password}` |

## CRUD resources

Every resource below supports `GET /<path>/` (list; `?page=&page_size=&q=&ordering=` plus `?<field>=`, `?<field>__gte|lte|icontains|in|isnull=` filters), `POST /<path>/`, `GET|PATCH|PUT|DELETE /<path>/<id>/` — subject to the roles shown. Read-only resources reject writes. Patient-role users only ever see rows that belong to them.

| Path | Read roles | Write roles | Delete roles |
|---|---|---|---|
| `/accounts/audit-logs/` | super_admin, hospital_admin | read-only | super_admin, hospital_admin |
| `/accounts/users/` | super_admin, hospital_admin, hr_manager | super_admin, hospital_admin | super_admin, hospital_admin |
| `/admissions/admissions/` | super_admin, hospital_admin, receptionist, doctor, nurse, billing_executive, pharmacist, lab_technician, patient | super_admin, hospital_admin, receptionist, doctor, nurse | super_admin, hospital_admin |
| `/admissions/bed-history/` | super_admin, hospital_admin, receptionist, doctor, nurse, billing_executive, pharmacist, lab_technician, patient | read-only | — |
| `/ai_assistant/audit-logs/` | super_admin, hospital_admin | read-only | super_admin, hospital_admin |
| `/ai_assistant/knowledge-documents/` | super_admin, hospital_admin, receptionist, doctor, nurse, pharmacist, lab_technician, billing_executive, accountant, inventory_manager, hr_manager | super_admin, hospital_admin | super_admin, hospital_admin |
| `/appointments/appointments/` | super_admin, hospital_admin, receptionist, doctor, nurse, billing_executive, patient | super_admin, hospital_admin, receptionist, doctor, patient | super_admin, hospital_admin, receptionist |
| `/billing/invoice-items/` | super_admin, hospital_admin, billing_executive, accountant, receptionist, patient | super_admin, hospital_admin, billing_executive, accountant, receptionist | super_admin, hospital_admin |
| `/billing/invoices/` | super_admin, hospital_admin, billing_executive, accountant, receptionist, patient | super_admin, hospital_admin, billing_executive, accountant, receptionist | super_admin, hospital_admin |
| `/billing/payments/` | super_admin, hospital_admin, billing_executive, accountant, receptionist, patient | super_admin, hospital_admin, billing_executive, accountant, receptionist | super_admin |
| `/billing/service-charges/` | super_admin, hospital_admin, billing_executive, accountant, receptionist, doctor | super_admin, hospital_admin, accountant | super_admin, hospital_admin |
| `/departments/departments/` | super_admin, hospital_admin, receptionist, doctor, nurse, pharmacist, lab_technician, billing_executive, accountant, inventory_manager, hr_manager | super_admin, hospital_admin | super_admin, hospital_admin |
| `/discharge/discharge-requests/` | super_admin, hospital_admin, doctor, nurse, billing_executive, receptionist, patient | super_admin, hospital_admin, doctor, nurse, billing_executive | super_admin, hospital_admin |
| `/discharge/discharge-summaries/` | super_admin, hospital_admin, doctor, nurse, billing_executive, receptionist, patient | super_admin, hospital_admin, doctor | super_admin, hospital_admin |
| `/doctors/doctor-leaves/` | super_admin, hospital_admin, receptionist, doctor, nurse, pharmacist, lab_technician, billing_executive, accountant, inventory_manager, hr_manager, patient | super_admin, hospital_admin, doctor, hr_manager | super_admin, hospital_admin |
| `/doctors/doctor-schedules/` | super_admin, hospital_admin, receptionist, doctor, nurse, pharmacist, lab_technician, billing_executive, accountant, inventory_manager, hr_manager, patient | super_admin, hospital_admin | super_admin, hospital_admin |
| `/doctors/doctors/` | super_admin, hospital_admin, receptionist, doctor, nurse, pharmacist, lab_technician, billing_executive, accountant, inventory_manager, hr_manager, patient | super_admin, hospital_admin | super_admin, hospital_admin |
| `/emergency/emergency-cases/` | super_admin, hospital_admin, doctor, nurse, receptionist | super_admin, hospital_admin, doctor, nurse, receptionist | super_admin, hospital_admin |
| `/emergency/emergency-treatments/` | super_admin, hospital_admin, doctor, nurse, receptionist | super_admin, hospital_admin, doctor, nurse, receptionist | super_admin, hospital_admin |
| `/emergency/triage-assessments/` | super_admin, hospital_admin, doctor, nurse, receptionist | super_admin, hospital_admin, doctor, nurse, receptionist | super_admin, hospital_admin |
| `/inventory/goods-receipt-items/` | super_admin, hospital_admin, inventory_manager, pharmacist, nurse, accountant | read-only | — |
| `/inventory/goods-receipts/` | super_admin, hospital_admin, inventory_manager, pharmacist, nurse, accountant | read-only | — |
| `/inventory/inventory-items/` | super_admin, hospital_admin, inventory_manager, pharmacist, nurse, accountant | super_admin, hospital_admin, inventory_manager | super_admin, hospital_admin |
| `/inventory/purchase-order-items/` | super_admin, hospital_admin, inventory_manager, pharmacist, nurse, accountant | super_admin, hospital_admin, inventory_manager | super_admin, hospital_admin |
| `/inventory/purchase-orders/` | super_admin, hospital_admin, inventory_manager, pharmacist, nurse, accountant | super_admin, hospital_admin, inventory_manager | super_admin, hospital_admin |
| `/inventory/stock-transactions/` | super_admin, hospital_admin, inventory_manager, pharmacist, nurse, accountant | read-only | — |
| `/inventory/stock-transfers/` | super_admin, hospital_admin, inventory_manager, pharmacist, nurse, accountant | read-only | — |
| `/inventory/suppliers/` | super_admin, hospital_admin, inventory_manager, pharmacist, accountant | super_admin, hospital_admin, inventory_manager | super_admin, hospital_admin |
| `/laboratory/lab-order-items/` | super_admin, hospital_admin, doctor, nurse, lab_technician, receptionist, billing_executive, patient | super_admin, hospital_admin, doctor, nurse, lab_technician, receptionist | super_admin, hospital_admin |
| `/laboratory/lab-orders/` | super_admin, hospital_admin, doctor, nurse, lab_technician, receptionist, billing_executive, patient | super_admin, hospital_admin, doctor, nurse, lab_technician, receptionist | super_admin, hospital_admin |
| `/laboratory/lab-results/` | super_admin, hospital_admin, doctor, nurse, lab_technician, receptionist, billing_executive, patient | super_admin, hospital_admin, lab_technician | super_admin, hospital_admin |
| `/laboratory/lab-samples/` | super_admin, hospital_admin, doctor, nurse, lab_technician, receptionist, billing_executive, patient | super_admin, hospital_admin, lab_technician, nurse | super_admin, hospital_admin |
| `/laboratory/lab-test-parameters/` | super_admin, hospital_admin, doctor, nurse, lab_technician | super_admin, hospital_admin, lab_technician | super_admin, hospital_admin |
| `/laboratory/lab-tests/` | super_admin, hospital_admin, doctor, nurse, lab_technician, receptionist, billing_executive | super_admin, hospital_admin, lab_technician | super_admin, hospital_admin |
| `/medical_records/medical-records/` | super_admin, hospital_admin, doctor, nurse, patient | super_admin, hospital_admin, doctor | super_admin, hospital_admin |
| `/medical_records/treatment-history/` | super_admin, hospital_admin, doctor, nurse, patient | super_admin, hospital_admin, doctor | super_admin, hospital_admin |
| `/nursing/care-plans/` | super_admin, hospital_admin, doctor, nurse | super_admin, hospital_admin, doctor, nurse | super_admin, hospital_admin |
| `/nursing/medication-administrations/` | super_admin, hospital_admin, doctor, nurse | super_admin, hospital_admin, doctor, nurse | super_admin, hospital_admin |
| `/nursing/nursing-assignments/` | super_admin, hospital_admin, doctor, nurse | super_admin, hospital_admin, doctor, nurse | super_admin, hospital_admin |
| `/nursing/nursing-notes/` | super_admin, hospital_admin, doctor, nurse | super_admin, hospital_admin, doctor, nurse | super_admin, hospital_admin |
| `/nursing/patient-vitals/` | super_admin, hospital_admin, doctor, nurse | super_admin, hospital_admin, doctor, nurse | super_admin, hospital_admin |
| `/opd/consultations/` | super_admin, hospital_admin, receptionist, doctor, nurse, billing_executive, patient | super_admin, hospital_admin, receptionist, doctor, nurse | super_admin, hospital_admin |
| `/opd/investigation-requests/` | super_admin, hospital_admin, receptionist, doctor, nurse, billing_executive, patient | super_admin, hospital_admin, receptionist, doctor, nurse | super_admin, hospital_admin |
| `/opd/opd-visits/` | super_admin, hospital_admin, receptionist, doctor, nurse, billing_executive, patient | super_admin, hospital_admin, receptionist, doctor, nurse | super_admin, hospital_admin |
| `/opd/opd-vitals/` | super_admin, hospital_admin, receptionist, doctor, nurse, billing_executive, patient | super_admin, hospital_admin, receptionist, doctor, nurse | super_admin, hospital_admin |
| `/operation_theatre/ot-rooms/` | super_admin, hospital_admin, doctor, nurse | super_admin, hospital_admin | super_admin, hospital_admin |
| `/operation_theatre/post-operative-notes/` | super_admin, hospital_admin, doctor, nurse | super_admin, hospital_admin, doctor, nurse | super_admin, hospital_admin |
| `/operation_theatre/pre-operative-checklists/` | super_admin, hospital_admin, doctor, nurse | super_admin, hospital_admin, doctor, nurse | super_admin, hospital_admin |
| `/operation_theatre/surgeries/` | super_admin, hospital_admin, doctor, nurse | super_admin, hospital_admin, doctor, nurse | super_admin, hospital_admin |
| `/patients/allergies/` | super_admin, hospital_admin, receptionist, doctor, nurse, pharmacist, lab_technician, billing_executive, accountant, patient | super_admin, hospital_admin, receptionist, doctor, nurse | super_admin, hospital_admin |
| `/patients/emergency-contacts/` | super_admin, hospital_admin, receptionist, doctor, nurse, pharmacist, lab_technician, billing_executive, accountant, patient | super_admin, hospital_admin, receptionist, doctor, nurse | super_admin, hospital_admin |
| `/patients/medical-history-entries/` | super_admin, hospital_admin, receptionist, doctor, nurse, pharmacist, lab_technician, billing_executive, accountant, patient | super_admin, hospital_admin, receptionist, doctor, nurse | super_admin, hospital_admin |
| `/patients/patient-documents/` | super_admin, hospital_admin, receptionist, doctor, nurse, pharmacist, lab_technician, billing_executive, accountant, patient | super_admin, hospital_admin, receptionist, doctor, nurse | super_admin, hospital_admin |
| `/patients/patients/` | super_admin, hospital_admin, receptionist, doctor, nurse, pharmacist, lab_technician, billing_executive, accountant, patient | super_admin, hospital_admin, receptionist, doctor, nurse | super_admin, hospital_admin |
| `/pharmacy/dispense-items/` | super_admin, hospital_admin, doctor, nurse, pharmacist, billing_executive, patient | read-only | — |
| `/pharmacy/dispenses/` | super_admin, hospital_admin, doctor, nurse, pharmacist, billing_executive, patient | read-only | — |
| `/pharmacy/medicine-batches/` | super_admin, hospital_admin, pharmacist, inventory_manager, nurse, doctor | super_admin, hospital_admin, pharmacist | super_admin, hospital_admin |
| `/pharmacy/medicine-returns/` | super_admin, hospital_admin, doctor, nurse, pharmacist, billing_executive, patient | read-only | — |
| `/pharmacy/medicines/` | super_admin, hospital_admin, doctor, nurse, pharmacist, billing_executive, inventory_manager | super_admin, hospital_admin, pharmacist | super_admin, hospital_admin |
| `/pharmacy/prescription-items/` | super_admin, hospital_admin, doctor, nurse, pharmacist, billing_executive, patient | super_admin, hospital_admin, doctor | super_admin, hospital_admin |
| `/pharmacy/prescriptions/` | super_admin, hospital_admin, doctor, nurse, pharmacist, billing_executive, patient | super_admin, hospital_admin, doctor | super_admin, hospital_admin |
| `/radiology/radiology-images/` | super_admin, hospital_admin, doctor, nurse, lab_technician, receptionist, billing_executive, patient | super_admin, hospital_admin, lab_technician | super_admin, hospital_admin |
| `/radiology/radiology-orders/` | super_admin, hospital_admin, doctor, nurse, lab_technician, receptionist, billing_executive, patient | super_admin, hospital_admin, doctor, nurse, lab_technician, receptionist | super_admin, hospital_admin |
| `/radiology/radiology-reports/` | super_admin, hospital_admin, doctor, nurse, lab_technician, receptionist, billing_executive, patient | super_admin, hospital_admin, lab_technician, doctor | super_admin, hospital_admin |
| `/radiology/radiology-studies/` | super_admin, hospital_admin, doctor, nurse, lab_technician, receptionist, billing_executive | super_admin, hospital_admin, lab_technician | super_admin, hospital_admin |
| `/staff/attendance/` | super_admin, hospital_admin, hr_manager | super_admin, hospital_admin, hr_manager | super_admin, hospital_admin |
| `/staff/employee-profiles/` | super_admin, hospital_admin, hr_manager, doctor, nurse | super_admin, hospital_admin, hr_manager | super_admin, hospital_admin |
| `/staff/leave-requests/` | super_admin, hospital_admin, hr_manager | super_admin, hospital_admin, hr_manager | super_admin, hospital_admin |
| `/staff/salary-records/` | super_admin, hospital_admin, hr_manager, accountant | super_admin, hospital_admin, hr_manager | super_admin, hospital_admin |
| `/staff/shift-assignments/` | super_admin, hospital_admin, hr_manager | super_admin, hospital_admin, hr_manager | super_admin, hospital_admin |
| `/staff/shifts/` | super_admin, hospital_admin, hr_manager | super_admin, hospital_admin, hr_manager | super_admin, hospital_admin |
| `/wards/beds/` | super_admin, hospital_admin, receptionist, doctor, nurse, pharmacist, lab_technician, billing_executive, accountant, inventory_manager, hr_manager | super_admin, hospital_admin, nurse | super_admin, hospital_admin |
| `/wards/wards/` | super_admin, hospital_admin, receptionist, doctor, nurse, pharmacist, lab_technician, billing_executive, accountant, inventory_manager, hr_manager | super_admin, hospital_admin | super_admin, hospital_admin |

## Workflow endpoints

These apply business rules (transactions, stock allocation, state machines). Roles are enforced by the view.

| Method | Path |
|---|---|
| POST | `/api/admissions/admissions/{id}/assign-bed/` |
| POST | `/api/admissions/admissions/{id}/transfer/` |
| GET | `/api/admissions/bed-board/` |
| POST | `/api/ai/actions/{id}/confirm/` |
| POST | `/api/ai/actions/{id}/reject/` |
| POST | `/api/ai/chat/` |
| GET/POST | `/api/ai/conversations/` |
| GET/DELETE | `/api/ai/conversations/{id}/` |
| POST | `/api/ai/knowledge/reindex/` |
| GET | `/api/ai/status/` |
| POST | `/api/appointments/appointments/{id}/cancel/` |
| POST | `/api/appointments/appointments/{id}/check-in/` |
| POST | `/api/appointments/appointments/{id}/reschedule/` |
| GET | `/api/appointments/slots/` |
| GET | `/api/billing/advance-balance/{patient_id}/` |
| POST | `/api/billing/invoices/{id}/apply-advance/` |
| POST | `/api/billing/invoices/{id}/cancel/` |
| POST | `/api/billing/invoices/{id}/issue/` |
| GET | `/api/billing/invoices/{id}/pdf/` |
| POST | `/api/billing/invoices/generate-ipd/` |
| POST | `/api/billing/invoices/generate-opd/` |
| GET | `/api/billing/payments/{id}/receipt/` |
| POST | `/api/discharge/discharge-requests/{id}/approve/` |
| POST | `/api/discharge/discharge-requests/{id}/clear-billing/` |
| POST | `/api/discharge/discharge-requests/{id}/complete/` |
| GET | `/api/discharge/discharge-requests/{id}/summary-pdf/` |
| POST | `/api/discharge/discharge-requests/initiate/` |
| POST | `/api/emergency/emergency-cases/{id}/allocate-bed/` |
| POST | `/api/emergency/emergency-cases/{id}/assign-doctor/` |
| POST | `/api/emergency/emergency-cases/{id}/convert-to-admission/` |
| POST | `/api/emergency/emergency-cases/{id}/triage/` |
| GET | `/api/files/{kind}/{id}/` |
| GET | `/api/health/` |
| GET | `/api/inventory/alerts/` |
| POST | `/api/inventory/purchase-orders/{id}/receive/` |
| POST | `/api/inventory/purchase-orders/{id}/status/` |
| POST | `/api/inventory/stock/move/` |
| POST | `/api/inventory/stock/transfer/` |
| POST | `/api/laboratory/lab-orders/{id}/assign/` |
| POST | `/api/laboratory/lab-orders/{id}/collect-sample/` |
| GET | `/api/laboratory/lab-orders/{id}/pdf/` |
| GET/POST | `/api/laboratory/lab-orders/{id}/results/` |
| POST | `/api/laboratory/lab-orders/{id}/verify/` |
| POST | `/api/laboratory/lab-orders/place/` |
| GET | `/api/medical_records/patient/{patient_id}/timeline/` |
| GET | `/api/notifications/` |
| POST | `/api/notifications/{id}/read/` |
| POST | `/api/notifications/read-all/` |
| POST | `/api/opd/opd-visits/{id}/complete/` |
| POST | `/api/opd/opd-visits/{id}/start/` |
| GET | `/api/opd/queue/` |
| POST | `/api/operation_theatre/surgeries/{id}/action/` |
| POST | `/api/pharmacy/dispenses/create/` |
| GET | `/api/pharmacy/prescriptions/{id}/full/` |
| POST | `/api/pharmacy/prescriptions/issue/` |
| POST | `/api/pharmacy/returns/create/` |
| GET | `/api/pharmacy/stock-alerts/` |
| POST | `/api/radiology/radiology-orders/{id}/finalize-report/` |
| GET | `/api/reports/` |
| GET | `/api/reports/{name}/` |
| GET | `/api/reports/dashboard/` |

`GET /meta/resources/` returns role-filtered resource metadata (fields, types, choices, relations) used by the UI to render forms and tables.
