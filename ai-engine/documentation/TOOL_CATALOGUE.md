# AI tool catalogue

The LLM can only call these server-side tools. Each is role-gated and every call (allowed or denied) is written to `AIAuditLog`.

| Tool | Allowed roles | Sensitive | Description |
|---|---|---|---|
| `patients_registered` | super_admin, hospital_admin, receptionist (+super admin) | no | Count patients registered on a date (default today). |
| `admitted_patients_count` | super_admin, hospital_admin, doctor, nurse, receptionist (+super admin) | no | Number of patients currently admitted (IPD). |
| `available_beds` | super_admin, hospital_admin, doctor, nurse, receptionist (+super admin) | no | List currently available beds grouped by ward. |
| `doctors_available_today` | super_admin, hospital_admin, receptionist, doctor, nurse, pharmacist, lab_technician, billing_executive, accountant, inventory_manager, hr_manager, patient (+super admin) | no | Doctors with a schedule (not on leave) on a date, with free slot counts. |
| `pending_lab_reports` | super_admin, hospital_admin, doctor, nurse, lab_technician (+super admin) | no | Count of laboratory orders not yet verified, by status. |
| `low_stock_medicines` | super_admin, hospital_admin, pharmacist, inventory_manager (+super admin) | no | Medicines at or below reorder level (non-expired stock). |
| `revenue_summary` | super_admin, hospital_admin, billing_executive, accountant (+super admin) | no | Billing and collection totals for a date range (default today). |
| `pending_appointments` | super_admin, hospital_admin, receptionist, doctor (+super admin) | no | Scheduled/confirmed appointments on a date (doctors see only their own). |
| `appointment_slots` | super_admin, hospital_admin, receptionist, doctor, nurse, pharmacist, lab_technician, billing_executive, accountant, inventory_manager, hr_manager, patient (+super admin) | no | Free appointment slots for a doctor on a date. |
| `search_hospital_policies` | super_admin, hospital_admin, receptionist, doctor, nurse, pharmacist, lab_technician, billing_executive, accountant, inventory_manager, hr_manager, patient (+super admin) | no | Search the hospital policy / SOP knowledge base (RAG). |
| `patient_summary` | super_admin, hospital_admin, doctor, nurse (+super admin) | no | Read-only summary of a patient's record by patient ID (e.g. YH2026000001). Audited. |
| `operational_report` | super_admin, hospital_admin (+super admin) | no | Hospital-wide operational snapshot for administrators. |
| `propose_book_appointment` | super_admin, hospital_admin, receptionist, doctor, patient (+super admin) | yes – needs human confirmation | Propose an appointment booking. Does NOT book: creates a pending action the human must confirm. |
