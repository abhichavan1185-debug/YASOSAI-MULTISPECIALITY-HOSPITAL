# Database schema

_Generated from the Django models (PostgreSQL). Regenerate after model changes._

79 application tables across 23 apps.

Key integrity rules enforced **in the database**:

- `appointments.uniq_active_doctor_slot` – partial unique index: one active appointment per doctor/date/start time (double-booking prevention).
- `admissions.uniq_open_admission_per_patient` – a patient can have only one non-discharged admission.
- `patients.uniq_patient_identity` – same name + DOB + phone cannot be registered twice.
- `wards.uniq_bed_in_ward`, `billing.payment_amount_positive`, `inventory_qty_non_negative`, `pharmacy.batch_available_lte_received`, `staff.uniq_salary_period`, etc.

Sequences for patient IDs, invoice/receipt numbers, tokens etc. use `core.Sequence` with `SELECT … FOR UPDATE` (gap-free per counter, concurrency safe).

## `core`

### Sequence  (`core_sequence`)

| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| name | CharField | unique |
| value | PositiveBigIntegerField |  |

## `accounts`

### User  (`accounts_user`)

| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| password | CharField |  |
| last_login | DateTimeField | nullable |
| is_superuser | BooleanField |  |
| username | CharField | unique |
| first_name | CharField |  |
| last_name | CharField |  |
| is_staff | BooleanField |  |
| is_active | BooleanField |  |
| date_joined | DateTimeField |  |
| email | CharField | unique |
| role | CharField | choices: super_admin, hospital_admin, receptionist, doctor, nurse, pharmacist, lab_technician, billing_executive, accountant, inventory_manager, hr_manager, patient |
| phone | CharField |  |
| must_change_password | BooleanField |  |

### AuditLog  (`accounts_auditlog`)

| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| user | ForeignKey | FK → `accounts.User` (SET_NULL); nullable |
| action | CharField |  |
| entity | CharField |  |
| entity_id | CharField |  |
| ip_address | GenericIPAddressField | nullable |
| detail | JSONField |  |
| created_at | DateTimeField |  |

Indexes: accounts_au_entity_ea368d_idx, accounts_au_created_606b86_idx

## `departments`

### Department  (`departments_department`)

| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| created_at | DateTimeField |  |
| updated_at | DateTimeField |  |
| code | CharField | unique |
| name | CharField | unique |
| description | TextField |  |
| head | ForeignKey | FK → `accounts.User` (SET_NULL); nullable |
| phone | CharField |  |
| location | CharField |  |
| is_clinical | BooleanField |  |
| is_active | BooleanField |  |

## `patients`

### Patient  (`patients_patient`)

| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| created_at | DateTimeField |  |
| updated_at | DateTimeField |  |
| patient_id | CharField | unique |
| first_name | CharField |  |
| last_name | CharField |  |
| date_of_birth | DateField |  |
| gender | CharField | choices: male, female, other |
| blood_group | CharField | choices: A+, A-, B+, B-, AB+, AB-, O+, O-, unknown |
| phone | CharField |  |
| alternate_phone | CharField |  |
| email | CharField |  |
| address_line | CharField |  |
| city | CharField |  |
| state | CharField |  |
| pincode | CharField |  |
| marital_status | CharField |  |
| occupation | CharField |  |
| id_proof_type | CharField |  |
| id_proof_number | CharField |  |
| user | OneToOneField | unique; FK → `accounts.User` (SET_NULL); nullable |
| registered_by | ForeignKey | FK → `accounts.User` (SET_NULL); nullable |
| is_active | BooleanField |  |

Constraints: uniq_patient_identity

Indexes: patients_pa_last_na_1b32a7_idx, patients_pa_phone_fc49bb_idx

### Allergy  (`patients_allergy`)

| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| created_at | DateTimeField |  |
| updated_at | DateTimeField |  |
| patient | ForeignKey | FK → `patients.Patient` (CASCADE) |
| allergen | CharField |  |
| reaction | CharField |  |
| severity | CharField | choices: mild, moderate, severe |
| notes | TextField |  |

Constraints: uniq_patient_allergen

### EmergencyContact  (`patients_emergencycontact`)

| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| created_at | DateTimeField |  |
| updated_at | DateTimeField |  |
| patient | ForeignKey | FK → `patients.Patient` (CASCADE) |
| name | CharField |  |
| relationship | CharField |  |
| phone | CharField |  |
| address | CharField |  |
| is_primary | BooleanField |  |

### MedicalHistoryEntry  (`patients_medicalhistoryentry`)

| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| created_at | DateTimeField |  |
| updated_at | DateTimeField |  |
| patient | ForeignKey | FK → `patients.Patient` (CASCADE) |
| kind | CharField | choices: chronic, surgical, family, medication, social, other |
| condition | CharField |  |
| since | DateField | nullable |
| notes | TextField |  |

### PatientDocument  (`patients_patientdocument`)

| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| created_at | DateTimeField |  |
| updated_at | DateTimeField |  |
| patient | ForeignKey | FK → `patients.Patient` (CASCADE) |
| title | CharField |  |
| doc_type | CharField |  |
| file | FileField |  |
| uploaded_by | ForeignKey | FK → `accounts.User` (SET_NULL); nullable |

## `doctors`

### Doctor  (`doctors_doctor`)

| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| created_at | DateTimeField |  |
| updated_at | DateTimeField |  |
| user | OneToOneField | unique; FK → `accounts.User` (PROTECT) |
| department | ForeignKey | FK → `departments.Department` (PROTECT) |
| specialization | CharField |  |
| qualifications | CharField |  |
| registration_number | CharField | unique |
| experience_years | PositiveSmallIntegerField |  |
| consultation_fee | DecimalField |  |
| follow_up_fee | DecimalField |  |
| bio | TextField |  |
| is_available | BooleanField |  |

### DoctorSchedule  (`doctors_doctorschedule`)

| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| created_at | DateTimeField |  |
| updated_at | DateTimeField |  |
| doctor | ForeignKey | FK → `doctors.Doctor` (CASCADE) |
| weekday | PositiveSmallIntegerField | choices: 0, 1, 2, 3, 4, 5, 6 |
| start_time | TimeField |  |
| end_time | TimeField |  |
| slot_minutes | PositiveSmallIntegerField |  |
| is_active | BooleanField |  |

Constraints: uniq_doctor_schedule

### DoctorLeave  (`doctors_doctorleave`)

| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| created_at | DateTimeField |  |
| updated_at | DateTimeField |  |
| doctor | ForeignKey | FK → `doctors.Doctor` (CASCADE) |
| start_date | DateField |  |
| end_date | DateField |  |
| reason | CharField |  |
| status | CharField | choices: pending, approved, rejected |
| approved_by | ForeignKey | FK → `accounts.User` (SET_NULL); nullable |

## `appointments`

### Appointment  (`appointments_appointment`)

| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| created_at | DateTimeField |  |
| updated_at | DateTimeField |  |
| patient | ForeignKey | FK → `patients.Patient` (PROTECT) |
| doctor | ForeignKey | FK → `doctors.Doctor` (PROTECT) |
| department | ForeignKey | FK → `departments.Department` (PROTECT) |
| appointment_date | DateField |  |
| start_time | TimeField |  |
| end_time | TimeField |  |
| status | CharField | choices: scheduled, confirmed, checked_in, completed, cancelled, no_show, rescheduled |
| appointment_type | CharField | choices: new, follow_up |
| reason | CharField |  |
| token_number | PositiveIntegerField | nullable |
| follow_up_of | ForeignKey | FK → `appointments.Appointment` (SET_NULL); nullable |
| rescheduled_from | ForeignKey | FK → `appointments.Appointment` (SET_NULL); nullable |
| cancel_reason | CharField |  |
| created_by | ForeignKey | FK → `accounts.User` (SET_NULL); nullable |

Constraints: uniq_active_doctor_slot

Indexes: appointment_appoint_c5b3da_idx, appointment_status_8fe9d7_idx

## `opd`

### OPDVisit  (`opd_opdvisit`)

| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| created_at | DateTimeField |  |
| updated_at | DateTimeField |  |
| patient | ForeignKey | FK → `patients.Patient` (PROTECT) |
| doctor | ForeignKey | FK → `doctors.Doctor` (PROTECT) |
| department | ForeignKey | FK → `departments.Department` (PROTECT) |
| appointment | OneToOneField | unique; FK → `appointments.Appointment` (SET_NULL); nullable |
| visit_date | DateField |  |
| token_number | PositiveIntegerField |  |
| status | CharField | choices: waiting, in_consultation, completed, cancelled |
| chief_complaint | CharField |  |
| is_follow_up | BooleanField |  |
| started_at | DateTimeField | nullable |
| completed_at | DateTimeField | nullable |
| created_by | ForeignKey | FK → `accounts.User` (SET_NULL); nullable |

Constraints: uniq_opd_token

### OPDVitals  (`opd_opdvitals`)

| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| created_at | DateTimeField |  |
| updated_at | DateTimeField |  |
| visit | ForeignKey | FK → `opd.OPDVisit` (CASCADE) |
| temperature_c | DecimalField | nullable |
| pulse_bpm | PositiveSmallIntegerField | nullable |
| bp_systolic | PositiveSmallIntegerField | nullable |
| bp_diastolic | PositiveSmallIntegerField | nullable |
| respiratory_rate | PositiveSmallIntegerField | nullable |
| spo2_percent | PositiveSmallIntegerField | nullable |
| weight_kg | DecimalField | nullable |
| height_cm | DecimalField | nullable |
| recorded_by | ForeignKey | FK → `accounts.User` (SET_NULL); nullable |

### Consultation  (`opd_consultation`)

| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| created_at | DateTimeField |  |
| updated_at | DateTimeField |  |
| visit | OneToOneField | unique; FK → `opd.OPDVisit` (CASCADE) |
| diagnosis | CharField |  |
| icd_code | CharField |  |
| clinical_notes | TextField |  |
| advice | TextField |  |
| follow_up_date | DateField | nullable |
| created_by | ForeignKey | FK → `accounts.User` (SET_NULL); nullable |

### InvestigationRequest  (`opd_investigationrequest`)

| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| created_at | DateTimeField |  |
| updated_at | DateTimeField |  |
| visit | ForeignKey | FK → `opd.OPDVisit` (CASCADE) |
| kind | CharField | choices: laboratory, radiology, other |
| name | CharField |  |
| notes | CharField |  |
| status | CharField | choices: requested, ordered, completed, cancelled |
| created_by | ForeignKey | FK → `accounts.User` (SET_NULL); nullable |

## `wards`

### Ward  (`wards_ward`)

| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| created_at | DateTimeField |  |
| updated_at | DateTimeField |  |
| code | CharField | unique |
| name | CharField | unique |
| ward_type | CharField | choices: general, semi_private, private, icu, hdu, nicu, emergency, maternity |
| floor | CharField |  |
| department | ForeignKey | FK → `departments.Department` (SET_NULL); nullable |
| is_active | BooleanField |  |

### Bed  (`wards_bed`)

| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| created_at | DateTimeField |  |
| updated_at | DateTimeField |  |
| ward | ForeignKey | FK → `wards.Ward` (PROTECT) |
| bed_number | CharField |  |
| status | CharField | choices: available, occupied, reserved, cleaning, maintenance |
| daily_charge | DecimalField |  |
| nursing_charge_per_day | DecimalField |  |
| notes | CharField |  |

Constraints: uniq_bed_in_ward

## `admissions`

### Admission  (`admissions_admission`)

| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| created_at | DateTimeField |  |
| updated_at | DateTimeField |  |
| admission_no | CharField | unique |
| patient | ForeignKey | FK → `patients.Patient` (PROTECT) |
| attending_doctor | ForeignKey | FK → `doctors.Doctor` (PROTECT) |
| department | ForeignKey | FK → `departments.Department` (PROTECT) |
| bed | ForeignKey | FK → `wards.Bed` (PROTECT); nullable |
| admission_type | CharField | choices: planned, emergency, transfer_in |
| status | CharField | choices: admitted, discharge_initiated, discharged |
| admitted_at | DateTimeField |  |
| discharged_at | DateTimeField | nullable |
| provisional_diagnosis | CharField |  |
| reason | TextField |  |
| admitted_by | ForeignKey | FK → `accounts.User` (SET_NULL); nullable |

Constraints: uniq_open_admission_per_patient

Indexes: admissions__status_94726f_idx

### BedHistory  (`admissions_bedhistory`)

| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| created_at | DateTimeField |  |
| updated_at | DateTimeField |  |
| admission | ForeignKey | FK → `admissions.Admission` (CASCADE) |
| bed | ForeignKey | FK → `wards.Bed` (PROTECT) |
| assigned_at | DateTimeField |  |
| released_at | DateTimeField | nullable |
| reason | CharField |  |
| assigned_by | ForeignKey | FK → `accounts.User` (SET_NULL); nullable |

## `pharmacy`

### Medicine  (`pharmacy_medicine`)

| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| created_at | DateTimeField |  |
| updated_at | DateTimeField |  |
| code | CharField | unique |
| brand_name | CharField |  |
| generic_name | CharField |  |
| form | CharField | choices: tablet, capsule, syrup, injection, ointment, drops, inhaler, infusion, other |
| strength | CharField |  |
| manufacturer | CharField |  |
| unit_price | DecimalField |  |
| reorder_level | PositiveIntegerField |  |
| requires_prescription | BooleanField |  |
| is_active | BooleanField |  |

Indexes: pharmacy_me_generic_ce9e34_idx, pharmacy_me_brand_n_d2eca4_idx

### MedicineBatch  (`pharmacy_medicinebatch`)

| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| created_at | DateTimeField |  |
| updated_at | DateTimeField |  |
| medicine | ForeignKey | FK → `pharmacy.Medicine` (PROTECT) |
| batch_number | CharField |  |
| expiry_date | DateField |  |
| quantity_received | PositiveIntegerField |  |
| quantity_available | PositiveIntegerField |  |
| purchase_price | DecimalField |  |
| mrp | DecimalField |  |
| supplier | ForeignKey | FK → `inventory.Supplier` (SET_NULL); nullable |
| received_on | DateField |  |

Constraints: uniq_medicine_batch, batch_available_lte_received

### Prescription  (`pharmacy_prescription`)

| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| created_at | DateTimeField |  |
| updated_at | DateTimeField |  |
| rx_number | CharField | unique |
| patient | ForeignKey | FK → `patients.Patient` (PROTECT) |
| doctor | ForeignKey | FK → `doctors.Doctor` (PROTECT) |
| opd_visit | ForeignKey | FK → `opd.OPDVisit` (SET_NULL); nullable |
| admission | ForeignKey | FK → `admissions.Admission` (SET_NULL); nullable |
| status | CharField | choices: issued, partially_dispensed, dispensed, cancelled |
| notes | TextField |  |

### PrescriptionItem  (`pharmacy_prescriptionitem`)

| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| created_at | DateTimeField |  |
| updated_at | DateTimeField |  |
| prescription | ForeignKey | FK → `pharmacy.Prescription` (CASCADE) |
| medicine | ForeignKey | FK → `pharmacy.Medicine` (PROTECT) |
| dosage | CharField |  |
| frequency | CharField |  |
| duration_days | PositiveSmallIntegerField |  |
| quantity | PositiveIntegerField |  |
| dispensed_quantity | PositiveIntegerField |  |
| instructions | CharField |  |

### Dispense  (`pharmacy_dispense`)

| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| created_at | DateTimeField |  |
| updated_at | DateTimeField |  |
| dispense_number | CharField | unique |
| patient | ForeignKey | FK → `patients.Patient` (PROTECT) |
| prescription | ForeignKey | FK → `pharmacy.Prescription` (PROTECT); nullable |
| admission | ForeignKey | FK → `admissions.Admission` (SET_NULL); nullable |
| total_amount | DecimalField |  |
| dispensed_by | ForeignKey | FK → `accounts.User` (SET_NULL); nullable |

### DispenseItem  (`pharmacy_dispenseitem`)

| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| created_at | DateTimeField |  |
| updated_at | DateTimeField |  |
| dispense | ForeignKey | FK → `pharmacy.Dispense` (CASCADE) |
| medicine | ForeignKey | FK → `pharmacy.Medicine` (PROTECT) |
| batch | ForeignKey | FK → `pharmacy.MedicineBatch` (PROTECT) |
| quantity | PositiveIntegerField |  |
| returned_quantity | PositiveIntegerField |  |
| unit_price | DecimalField |  |

### MedicineReturn  (`pharmacy_medicinereturn`)

| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| created_at | DateTimeField |  |
| updated_at | DateTimeField |  |
| dispense_item | ForeignKey | FK → `pharmacy.DispenseItem` (PROTECT) |
| quantity | PositiveIntegerField |  |
| reason | CharField |  |
| restock | BooleanField |  |
| refund_amount | DecimalField |  |
| returned_by | ForeignKey | FK → `accounts.User` (SET_NULL); nullable |

## `nursing`

### NursingAssignment  (`nursing_nursingassignment`)

| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| created_at | DateTimeField |  |
| updated_at | DateTimeField |  |
| admission | ForeignKey | FK → `admissions.Admission` (CASCADE) |
| nurse | ForeignKey | FK → `accounts.User` (PROTECT) |
| shift | CharField | choices: morning, evening, night |
| start_date | DateField |  |
| end_date | DateField | nullable |
| notes | CharField |  |

### PatientVitals  (`nursing_patientvitals`)

| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| created_at | DateTimeField |  |
| updated_at | DateTimeField |  |
| admission | ForeignKey | FK → `admissions.Admission` (CASCADE) |
| recorded_at | DateTimeField |  |
| temperature_c | DecimalField | nullable |
| pulse_bpm | PositiveSmallIntegerField | nullable |
| bp_systolic | PositiveSmallIntegerField | nullable |
| bp_diastolic | PositiveSmallIntegerField | nullable |
| respiratory_rate | PositiveSmallIntegerField | nullable |
| spo2_percent | PositiveSmallIntegerField | nullable |
| blood_glucose | DecimalField | nullable |
| pain_score | PositiveSmallIntegerField | nullable |
| recorded_by | ForeignKey | FK → `accounts.User` (SET_NULL); nullable |

### MedicationAdministration  (`nursing_medicationadministration`)

| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| created_at | DateTimeField |  |
| updated_at | DateTimeField |  |
| admission | ForeignKey | FK → `admissions.Admission` (CASCADE) |
| medicine | ForeignKey | FK → `pharmacy.Medicine` (PROTECT) |
| dose | CharField |  |
| route | CharField |  |
| scheduled_at | DateTimeField |  |
| administered_at | DateTimeField | nullable |
| status | CharField | choices: scheduled, given, held, refused, missed |
| administered_by | ForeignKey | FK → `accounts.User` (SET_NULL); nullable |
| notes | CharField |  |

### NursingNote  (`nursing_nursingnote`)

| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| created_at | DateTimeField |  |
| updated_at | DateTimeField |  |
| admission | ForeignKey | FK → `admissions.Admission` (CASCADE) |
| category | CharField |  |
| note | TextField |  |
| written_by | ForeignKey | FK → `accounts.User` (SET_NULL); nullable |

### CarePlan  (`nursing_careplan`)

| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| created_at | DateTimeField |  |
| updated_at | DateTimeField |  |
| admission | ForeignKey | FK → `admissions.Admission` (CASCADE) |
| problem | CharField |  |
| goal | CharField |  |
| interventions | TextField |  |
| status | CharField | choices: active, achieved, discontinued |
| start_date | DateField |  |
| review_date | DateField | nullable |
| created_by | ForeignKey | FK → `accounts.User` (SET_NULL); nullable |

## `medical_records`

### MedicalRecord  (`medical_records_medicalrecord`)

| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| created_at | DateTimeField |  |
| updated_at | DateTimeField |  |
| patient | ForeignKey | FK → `patients.Patient` (PROTECT) |
| doctor | ForeignKey | FK → `doctors.Doctor` (SET_NULL); nullable |
| record_type | CharField | choices: consultation, diagnosis, prescription, laboratory, radiology, treatment, discharge_summary, note |
| title | CharField |  |
| summary | TextField |  |
| source_app | CharField |  |
| source_id | CharField |  |
| recorded_at | DateTimeField |  |
| created_by | ForeignKey | FK → `accounts.User` (SET_NULL); nullable |

Indexes: medical_rec_patient_a03d16_idx

### TreatmentHistory  (`medical_records_treatmenthistory`)

| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| created_at | DateTimeField |  |
| updated_at | DateTimeField |  |
| patient | ForeignKey | FK → `patients.Patient` (PROTECT) |
| doctor | ForeignKey | FK → `doctors.Doctor` (SET_NULL); nullable |
| condition | CharField |  |
| treatment | TextField |  |
| started_on | DateField |  |
| ended_on | DateField | nullable |
| outcome | CharField |  |

## `laboratory`

### LabTest  (`laboratory_labtest`)

| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| created_at | DateTimeField |  |
| updated_at | DateTimeField |  |
| code | CharField | unique |
| name | CharField |  |
| category | CharField |  |
| sample_type | CharField |  |
| price | DecimalField |  |
| turnaround_hours | PositiveSmallIntegerField |  |
| is_active | BooleanField |  |

### LabTestParameter  (`laboratory_labtestparameter`)

| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| created_at | DateTimeField |  |
| updated_at | DateTimeField |  |
| test | ForeignKey | FK → `laboratory.LabTest` (CASCADE) |
| name | CharField |  |
| unit | CharField |  |
| ref_low | DecimalField | nullable |
| ref_high | DecimalField | nullable |
| critical_low | DecimalField | nullable |
| critical_high | DecimalField | nullable |
| reference_text | CharField |  |

Constraints: uniq_param_per_test

### LabOrder  (`laboratory_laborder`)

| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| created_at | DateTimeField |  |
| updated_at | DateTimeField |  |
| order_number | CharField | unique |
| patient | ForeignKey | FK → `patients.Patient` (PROTECT) |
| doctor | ForeignKey | FK → `doctors.Doctor` (SET_NULL); nullable |
| opd_visit | ForeignKey | FK → `opd.OPDVisit` (SET_NULL); nullable |
| admission | ForeignKey | FK → `admissions.Admission` (SET_NULL); nullable |
| status | CharField | choices: requested, sample_collected, in_progress, resulted, verified, cancelled |
| priority | CharField | choices: routine, urgent, stat |
| clinical_notes | CharField |  |
| assigned_to | ForeignKey | FK → `accounts.User` (SET_NULL); nullable |
| created_by | ForeignKey | FK → `accounts.User` (SET_NULL); nullable |

Indexes: laboratory__status_a16991_idx

### LabOrderItem  (`laboratory_laborderitem`)

| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| created_at | DateTimeField |  |
| updated_at | DateTimeField |  |
| order | ForeignKey | FK → `laboratory.LabOrder` (CASCADE) |
| test | ForeignKey | FK → `laboratory.LabTest` (PROTECT) |
| price | DecimalField |  |

Constraints: uniq_test_per_order

### LabSample  (`laboratory_labsample`)

| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| created_at | DateTimeField |  |
| updated_at | DateTimeField |  |
| order | ForeignKey | FK → `laboratory.LabOrder` (CASCADE) |
| barcode | CharField | unique |
| sample_type | CharField |  |
| status | CharField | choices: collected, received, processing, stored, discarded, rejected |
| collected_at | DateTimeField |  |
| collected_by | ForeignKey | FK → `accounts.User` (SET_NULL); nullable |
| notes | CharField |  |

### LabResult  (`laboratory_labresult`)

| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| created_at | DateTimeField |  |
| updated_at | DateTimeField |  |
| order_item | ForeignKey | FK → `laboratory.LabOrderItem` (CASCADE) |
| parameter | ForeignKey | FK → `laboratory.LabTestParameter` (PROTECT) |
| value | CharField |  |
| numeric_value | DecimalField | nullable |
| flag | CharField | choices: normal, low, high, critical, n/a |
| remarks | CharField |  |
| entered_by | ForeignKey | FK → `accounts.User` (SET_NULL); nullable |
| verified_by | ForeignKey | FK → `accounts.User` (SET_NULL); nullable |
| verified_at | DateTimeField | nullable |

Constraints: uniq_result_per_param

## `radiology`

### RadiologyStudy  (`radiology_radiologystudy`)

| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| created_at | DateTimeField |  |
| updated_at | DateTimeField |  |
| code | CharField | unique |
| name | CharField |  |
| modality | CharField | choices: xray, ct, mri, ultrasound, other |
| body_part | CharField |  |
| price | DecimalField |  |
| preparation | CharField |  |
| is_active | BooleanField |  |

### RadiologyOrder  (`radiology_radiologyorder`)

| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| created_at | DateTimeField |  |
| updated_at | DateTimeField |  |
| order_number | CharField | unique |
| patient | ForeignKey | FK → `patients.Patient` (PROTECT) |
| doctor | ForeignKey | FK → `doctors.Doctor` (SET_NULL); nullable |
| study | ForeignKey | FK → `radiology.RadiologyStudy` (PROTECT) |
| opd_visit | ForeignKey | FK → `opd.OPDVisit` (SET_NULL); nullable |
| admission | ForeignKey | FK → `admissions.Admission` (SET_NULL); nullable |
| status | CharField | choices: requested, scheduled, in_progress, completed, reported, cancelled |
| priority | CharField | choices: routine, urgent, stat |
| clinical_information | CharField |  |
| scheduled_at | DateTimeField | nullable |
| technician | ForeignKey | FK → `accounts.User` (SET_NULL); nullable |
| price | DecimalField |  |
| created_by | ForeignKey | FK → `accounts.User` (SET_NULL); nullable |

### RadiologyReport  (`radiology_radiologyreport`)

| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| created_at | DateTimeField |  |
| updated_at | DateTimeField |  |
| order | OneToOneField | unique; FK → `radiology.RadiologyOrder` (CASCADE) |
| findings | TextField |  |
| impression | TextField |  |
| reported_by | ForeignKey | FK → `accounts.User` (SET_NULL); nullable |
| is_final | BooleanField |  |

### RadiologyImage  (`radiology_radiologyimage`)

| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| created_at | DateTimeField |  |
| updated_at | DateTimeField |  |
| order | ForeignKey | FK → `radiology.RadiologyOrder` (CASCADE) |
| image | FileField |  |
| caption | CharField |  |
| uploaded_by | ForeignKey | FK → `accounts.User` (SET_NULL); nullable |

## `inventory`

### Supplier  (`inventory_supplier`)

| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| created_at | DateTimeField |  |
| updated_at | DateTimeField |  |
| name | CharField | unique |
| contact_person | CharField |  |
| phone | CharField |  |
| email | CharField |  |
| address | CharField |  |
| gstin | CharField |  |
| is_active | BooleanField |  |

### InventoryItem  (`inventory_inventoryitem`)

| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| created_at | DateTimeField |  |
| updated_at | DateTimeField |  |
| code | CharField | unique |
| name | CharField |  |
| category | CharField | choices: supply, consumable, equipment, general |
| unit | CharField |  |
| quantity_on_hand | IntegerField |  |
| reorder_level | PositiveIntegerField |  |
| location | CharField |  |
| unit_cost | DecimalField |  |
| expiry_date | DateField | nullable |
| is_active | BooleanField |  |

Constraints: inventory_qty_non_negative

### StockTransaction  (`inventory_stocktransaction`)

| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| created_at | DateTimeField |  |
| updated_at | DateTimeField |  |
| item | ForeignKey | FK → `inventory.InventoryItem` (PROTECT) |
| txn_type | CharField | choices: in, out, adjust |
| quantity | IntegerField |  |
| reference | CharField |  |
| remarks | CharField |  |
| performed_by | ForeignKey | FK → `accounts.User` (SET_NULL); nullable |

### StockTransfer  (`inventory_stocktransfer`)

| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| created_at | DateTimeField |  |
| updated_at | DateTimeField |  |
| item | ForeignKey | FK → `inventory.InventoryItem` (PROTECT) |
| quantity | PositiveIntegerField |  |
| from_location | CharField |  |
| to_location | CharField |  |
| remarks | CharField |  |
| transferred_by | ForeignKey | FK → `accounts.User` (SET_NULL); nullable |

### PurchaseOrder  (`inventory_purchaseorder`)

| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| created_at | DateTimeField |  |
| updated_at | DateTimeField |  |
| po_number | CharField | unique |
| supplier | ForeignKey | FK → `inventory.Supplier` (PROTECT) |
| status | CharField | choices: draft, ordered, partially_received, received, cancelled |
| order_date | DateField |  |
| expected_date | DateField | nullable |
| notes | CharField |  |
| created_by | ForeignKey | FK → `accounts.User` (SET_NULL); nullable |

### PurchaseOrderItem  (`inventory_purchaseorderitem`)

| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| created_at | DateTimeField |  |
| updated_at | DateTimeField |  |
| purchase_order | ForeignKey | FK → `inventory.PurchaseOrder` (CASCADE) |
| item | ForeignKey | FK → `inventory.InventoryItem` (PROTECT) |
| quantity | PositiveIntegerField |  |
| unit_cost | DecimalField |  |
| received_quantity | PositiveIntegerField |  |

### GoodsReceipt  (`inventory_goodsreceipt`)

| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| created_at | DateTimeField |  |
| updated_at | DateTimeField |  |
| grn_number | CharField | unique |
| purchase_order | ForeignKey | FK → `inventory.PurchaseOrder` (PROTECT) |
| received_on | DateField |  |
| invoice_reference | CharField |  |
| notes | CharField |  |
| received_by | ForeignKey | FK → `accounts.User` (SET_NULL); nullable |

### GoodsReceiptItem  (`inventory_goodsreceiptitem`)

| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| created_at | DateTimeField |  |
| updated_at | DateTimeField |  |
| receipt | ForeignKey | FK → `inventory.GoodsReceipt` (CASCADE) |
| po_item | ForeignKey | FK → `inventory.PurchaseOrderItem` (PROTECT) |
| quantity | PositiveIntegerField |  |

## `billing`

### ServiceCharge  (`billing_servicecharge`)

| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| created_at | DateTimeField |  |
| updated_at | DateTimeField |  |
| code | CharField | unique |
| name | CharField |  |
| category | CharField | choices: consultation, room, nursing, laboratory, pharmacy, radiology, procedure, emergency, other |
| price | DecimalField |  |
| is_active | BooleanField |  |

### Invoice  (`billing_invoice`)

| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| created_at | DateTimeField |  |
| updated_at | DateTimeField |  |
| invoice_number | CharField | unique |
| patient | ForeignKey | FK → `patients.Patient` (PROTECT) |
| invoice_type | CharField | choices: opd, ipd, pharmacy, emergency, other |
| admission | ForeignKey | FK → `admissions.Admission` (PROTECT); nullable |
| opd_visit | ForeignKey | FK → `opd.OPDVisit` (PROTECT); nullable |
| status | CharField | choices: draft, issued, partially_paid, paid, cancelled |
| subtotal | DecimalField |  |
| discount_amount | DecimalField |  |
| discount_reason | CharField |  |
| tax_amount | DecimalField |  |
| total_amount | DecimalField |  |
| amount_paid | DecimalField |  |
| balance_due | DecimalField |  |
| notes | CharField |  |
| created_by | ForeignKey | FK → `accounts.User` (SET_NULL); nullable |

Indexes: billing_inv_status_541249_idx, billing_inv_created_1e16da_idx

### InvoiceItem  (`billing_invoiceitem`)

| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| created_at | DateTimeField |  |
| updated_at | DateTimeField |  |
| invoice | ForeignKey | FK → `billing.Invoice` (CASCADE) |
| category | CharField | choices: consultation, room, nursing, laboratory, pharmacy, radiology, procedure, emergency, other |
| description | CharField |  |
| quantity | DecimalField |  |
| unit_price | DecimalField |  |
| amount | DecimalField |  |
| source_type | CharField |  |
| source_id | CharField |  |

Constraints: uniq_invoice_source

### Payment  (`billing_payment`)

| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| created_at | DateTimeField |  |
| updated_at | DateTimeField |  |
| receipt_number | CharField | unique |
| patient | ForeignKey | FK → `patients.Patient` (PROTECT) |
| invoice | ForeignKey | FK → `billing.Invoice` (PROTECT); nullable |
| payment_type | CharField | choices: payment, advance, refund |
| method | CharField | choices: cash, upi, card, bank_transfer, advance_adjustment |
| amount | DecimalField |  |
| reference | CharField |  |
| notes | CharField |  |
| received_by | ForeignKey | FK → `accounts.User` (SET_NULL); nullable |
| paid_at | DateTimeField |  |

Constraints: payment_amount_positive

## `discharge`

### DischargeRequest  (`discharge_dischargerequest`)

| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| created_at | DateTimeField |  |
| updated_at | DateTimeField |  |
| admission | OneToOneField | unique; FK → `admissions.Admission` (PROTECT) |
| status | CharField | choices: requested, doctor_approved, billing_cleared, completed, rejected |
| requested_by | ForeignKey | FK → `accounts.User` (SET_NULL); nullable |
| approved_by | ForeignKey | FK → `accounts.User` (SET_NULL); nullable |
| approved_at | DateTimeField | nullable |
| completed_at | DateTimeField | nullable |
| remarks | CharField |  |

### DischargeSummary  (`discharge_dischargesummary`)

| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| created_at | DateTimeField |  |
| updated_at | DateTimeField |  |
| request | OneToOneField | unique; FK → `discharge.DischargeRequest` (CASCADE) |
| final_diagnosis | CharField |  |
| treatment_summary | TextField |  |
| medication_summary | TextField |  |
| discharge_instructions | TextField |  |
| condition_at_discharge | CharField | choices: recovered, improved, stable, referred, lama, deceased |
| follow_up_date | DateField | nullable |
| follow_up_notes | CharField |  |
| prepared_by | ForeignKey | FK → `accounts.User` (SET_NULL); nullable |

## `staff`

### EmployeeProfile  (`staff_employeeprofile`)

| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| created_at | DateTimeField |  |
| updated_at | DateTimeField |  |
| user | OneToOneField | unique; FK → `accounts.User` (PROTECT) |
| employee_code | CharField | unique |
| department | ForeignKey | FK → `departments.Department` (SET_NULL); nullable |
| designation | CharField |  |
| joining_date | DateField |  |
| base_salary | DecimalField |  |
| address | CharField |  |
| emergency_contact | CharField |  |
| is_active | BooleanField |  |

### Shift  (`staff_shift`)

| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| created_at | DateTimeField |  |
| updated_at | DateTimeField |  |
| name | CharField | unique |
| start_time | TimeField |  |
| end_time | TimeField |  |

### ShiftAssignment  (`staff_shiftassignment`)

| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| created_at | DateTimeField |  |
| updated_at | DateTimeField |  |
| employee | ForeignKey | FK → `staff.EmployeeProfile` (CASCADE) |
| shift | ForeignKey | FK → `staff.Shift` (PROTECT) |
| date | DateField |  |
| ward | ForeignKey | FK → `wards.Ward` (SET_NULL); nullable |

Constraints: uniq_shift_assignment

### Attendance  (`staff_attendance`)

| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| created_at | DateTimeField |  |
| updated_at | DateTimeField |  |
| employee | ForeignKey | FK → `staff.EmployeeProfile` (CASCADE) |
| date | DateField |  |
| status | CharField | choices: present, absent, half_day, leave, holiday |
| check_in | TimeField | nullable |
| check_out | TimeField | nullable |
| notes | CharField |  |

Constraints: uniq_attendance_day

### LeaveRequest  (`staff_leaverequest`)

| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| created_at | DateTimeField |  |
| updated_at | DateTimeField |  |
| employee | ForeignKey | FK → `staff.EmployeeProfile` (CASCADE) |
| leave_type | CharField | choices: casual, sick, earned, maternity, unpaid |
| start_date | DateField |  |
| end_date | DateField |  |
| reason | CharField |  |
| status | CharField | choices: pending, approved, rejected |
| decided_by | ForeignKey | FK → `accounts.User` (SET_NULL); nullable |

### SalaryRecord  (`staff_salaryrecord`)

| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| created_at | DateTimeField |  |
| updated_at | DateTimeField |  |
| employee | ForeignKey | FK → `staff.EmployeeProfile` (PROTECT) |
| month | PositiveSmallIntegerField |  |
| year | PositiveSmallIntegerField |  |
| basic | DecimalField |  |
| allowances | DecimalField |  |
| deductions | DecimalField |  |
| net_pay | DecimalField |  |
| status | CharField | choices: draft, approved, paid |
| paid_on | DateField | nullable |

Constraints: uniq_salary_period, salary_month_valid

## `operation_theatre`

### OTRoom  (`operation_theatre_otroom`)

| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| created_at | DateTimeField |  |
| updated_at | DateTimeField |  |
| code | CharField | unique |
| name | CharField | unique |
| floor | CharField |  |
| status | CharField | choices: available, in_use, cleaning, maintenance |
| equipment_notes | CharField |  |

### Surgery  (`operation_theatre_surgery`)

| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| created_at | DateTimeField |  |
| updated_at | DateTimeField |  |
| patient | ForeignKey | FK → `patients.Patient` (PROTECT) |
| admission | ForeignKey | FK → `admissions.Admission` (SET_NULL); nullable |
| procedure_name | CharField |  |
| ot_room | ForeignKey | FK → `operation_theatre.OTRoom` (PROTECT) |
| surgeon | ForeignKey | FK → `doctors.Doctor` (PROTECT) |
| anaesthetist | ForeignKey | FK → `doctors.Doctor` (PROTECT); nullable |
| scheduled_start | DateTimeField |  |
| scheduled_end | DateTimeField |  |
| actual_start | DateTimeField | nullable |
| actual_end | DateTimeField | nullable |
| status | CharField | choices: scheduled, pre_op, in_progress, completed, cancelled, postponed |
| priority | CharField | choices: elective, urgent, emergency |
| notes | TextField |  |
| created_by | ForeignKey | FK → `accounts.User` (SET_NULL); nullable |

### PreOpChecklist  (`operation_theatre_preopchecklist`)

| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| created_at | DateTimeField |  |
| updated_at | DateTimeField |  |
| surgery | OneToOneField | unique; FK → `operation_theatre.Surgery` (CASCADE) |
| consent_signed | BooleanField |  |
| fasting_confirmed | BooleanField |  |
| site_marked | BooleanField |  |
| allergies_checked | BooleanField |  |
| investigations_reviewed | BooleanField |  |
| blood_arranged | BooleanField |  |
| anaesthesia_cleared | BooleanField |  |
| notes | CharField |  |
| completed_by | ForeignKey | FK → `accounts.User` (SET_NULL); nullable |

### PostOpNote  (`operation_theatre_postopnote`)

| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| created_at | DateTimeField |  |
| updated_at | DateTimeField |  |
| surgery | ForeignKey | FK → `operation_theatre.Surgery` (CASCADE) |
| procedure_performed | TextField |  |
| complications | TextField |  |
| recovery_instructions | TextField |  |
| written_by | ForeignKey | FK → `accounts.User` (SET_NULL); nullable |

## `emergency`

### EmergencyCase  (`emergency_emergencycase`)

| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| created_at | DateTimeField |  |
| updated_at | DateTimeField |  |
| case_number | CharField | unique |
| patient | ForeignKey | FK → `patients.Patient` (PROTECT); nullable |
| unidentified_name | CharField |  |
| unidentified_age_estimate | PositiveSmallIntegerField | nullable |
| arrival_mode | CharField | choices: walk_in, ambulance, police, referred |
| arrived_at | DateTimeField |  |
| chief_complaint | CharField |  |
| triage_level | PositiveSmallIntegerField | nullable; choices: 1, 2, 3, 4, 5 |
| status | CharField | choices: waiting, triaged, under_treatment, admitted, discharged, referred, deceased |
| assigned_doctor | ForeignKey | FK → `doctors.Doctor` (SET_NULL); nullable |
| bed | ForeignKey | FK → `wards.Bed` (SET_NULL); nullable |
| admission | OneToOneField | unique; FK → `admissions.Admission` (SET_NULL); nullable |
| created_by | ForeignKey | FK → `accounts.User` (SET_NULL); nullable |

Indexes: emergency_e_status_d19bd6_idx

### TriageAssessment  (`emergency_triageassessment`)

| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| created_at | DateTimeField |  |
| updated_at | DateTimeField |  |
| case | ForeignKey | FK → `emergency.EmergencyCase` (CASCADE) |
| triage_level | PositiveSmallIntegerField | choices: 1, 2, 3, 4, 5 |
| temperature_c | DecimalField | nullable |
| pulse_bpm | PositiveSmallIntegerField | nullable |
| bp_systolic | PositiveSmallIntegerField | nullable |
| bp_diastolic | PositiveSmallIntegerField | nullable |
| spo2_percent | PositiveSmallIntegerField | nullable |
| gcs_score | PositiveSmallIntegerField | nullable |
| notes | TextField |  |
| assessed_by | ForeignKey | FK → `accounts.User` (SET_NULL); nullable |

### EmergencyTreatment  (`emergency_emergencytreatment`)

| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| created_at | DateTimeField |  |
| updated_at | DateTimeField |  |
| case | ForeignKey | FK → `emergency.EmergencyCase` (CASCADE) |
| treatment | TextField |  |
| performed_at | DateTimeField |  |
| performed_by | ForeignKey | FK → `accounts.User` (SET_NULL); nullable |

## `ai_assistant`

### Conversation  (`ai_assistant_conversation`)

| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| created_at | DateTimeField |  |
| updated_at | DateTimeField |  |
| user | ForeignKey | FK → `accounts.User` (CASCADE) |
| title | CharField |  |

### Message  (`ai_assistant_message`)

| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| created_at | DateTimeField |  |
| updated_at | DateTimeField |  |
| conversation | ForeignKey | FK → `ai_assistant.Conversation` (CASCADE) |
| role | CharField | choices: user, assistant, tool, system |
| content | TextField |  |
| tool_name | CharField |  |
| tool_payload | JSONField |  |
| is_ai_generated | BooleanField |  |

### AIAuditLog  (`ai_assistant_aiauditlog`)

| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| user | ForeignKey | FK → `accounts.User` (SET_NULL); nullable |
| conversation | ForeignKey | FK → `ai_assistant.Conversation` (SET_NULL); nullable |
| event | CharField |  |
| tool_name | CharField |  |
| arguments | JSONField |  |
| allowed | BooleanField |  |
| result_summary | CharField |  |
| provider | CharField |  |
| created_at | DateTimeField |  |

### KnowledgeDocument  (`ai_assistant_knowledgedocument`)

| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| created_at | DateTimeField |  |
| updated_at | DateTimeField |  |
| title | CharField |  |
| category | CharField | choices: policy, sop, faq, other |
| content | TextField |  |
| uploaded_by | ForeignKey | FK → `accounts.User` (SET_NULL); nullable |
| is_active | BooleanField |  |

### KnowledgeChunk  (`ai_assistant_knowledgechunk`)

| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| document | ForeignKey | FK → `ai_assistant.KnowledgeDocument` (CASCADE) |
| chunk_index | PositiveIntegerField |  |
| content | TextField |  |
| embedding | JSONField |  |
| embedding_model | CharField |  |

Constraints: uniq_chunk_index

### PendingAction  (`ai_assistant_pendingaction`)

| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| created_at | DateTimeField |  |
| updated_at | DateTimeField |  |
| user | ForeignKey | FK → `accounts.User` (CASCADE) |
| conversation | ForeignKey | FK → `ai_assistant.Conversation` (SET_NULL); nullable |
| action_type | CharField |  |
| summary | CharField |  |
| payload | JSONField |  |
| status | CharField | choices: pending, confirmed, rejected, failed |
| result | JSONField |  |

## `notifications`

### Notification  (`notifications_notification`)

| Field | Type | Notes |
|---|---|---|
| id | BigAutoField | PK |
| created_at | DateTimeField |  |
| updated_at | DateTimeField |  |
| recipient | ForeignKey | FK → `accounts.User` (CASCADE) |
| title | CharField |  |
| message | TextField |  |
| level | CharField | choices: info, success, warning, critical |
| category | CharField |  |
| link | CharField |  |
| is_read | BooleanField |  |
| read_at | DateTimeField | nullable |

Indexes: notificatio_recipie_4e3567_idx
