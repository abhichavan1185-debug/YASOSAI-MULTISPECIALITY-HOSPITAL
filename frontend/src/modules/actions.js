/**
 * Declarative row actions per resource. Each action POSTs to a workflow endpoint (the server enforces
 * the rules and the role). `fields` describe the small dialog shown to collect input.
 *  kind: 'post' (default) | 'pdf' | 'navigate'
 */
const ref = (name, label, related, extra = {}) => ({ name, label, type: 'reference', related, required: true, ...extra });
const text = (name, label, extra = {}) => ({ name, label, type: 'text', ...extra });
const num = (name, label, extra = {}) => ({ name, label, type: 'number', ...extra });

export const ROW_ACTIONS = {
  'appointments/appointments': [
    { label: 'Check in', url: (r) => `/appointments/appointments/${r.id}/check-in/`, when: (r) => ['scheduled', 'confirmed'].includes(r.status), roles: ['hospital_admin', 'receptionist', 'nurse'] },
    { label: 'Cancel', danger: true, url: (r) => `/appointments/appointments/${r.id}/cancel/`, when: (r) => ['scheduled', 'confirmed'].includes(r.status), fields: [text('reason', 'Reason')], roles: ['hospital_admin', 'receptionist', 'doctor', 'patient'] },
  ],
  'opd/opd-visits': [
    { label: 'Start', url: (r) => `/opd/opd-visits/${r.id}/start/`, when: (r) => r.status === 'waiting', roles: ['hospital_admin', 'doctor', 'nurse'] },
    { label: 'Complete', url: (r) => `/opd/opd-visits/${r.id}/complete/`, when: (r) => r.status === 'in_consultation', roles: ['hospital_admin', 'doctor', 'nurse'] },
    { label: 'Create invoice', url: () => '/billing/invoices/generate-opd/', body: (r) => ({ opd_visit: r.id }), then: (res) => `/invoices/${res.id}`, roles: ['hospital_admin', 'billing_executive', 'accountant', 'receptionist'] },
    { label: 'Patient record', kind: 'navigate', to: (r) => `/patients/${r.patient}/record`, roles: ['hospital_admin', 'doctor', 'nurse'] },
  ],
  'admissions/admissions': [
    { label: 'Transfer bed', url: (r) => `/admissions/admissions/${r.id}/transfer/`, when: (r) => r.status !== 'discharged', fields: [ref('bed', 'New bed', 'wards/beds', { filter: { status: 'available' } }), text('reason', 'Reason')], roles: ['hospital_admin', 'doctor', 'nurse', 'receptionist'] },
    { label: 'Assign bed', url: (r) => `/admissions/admissions/${r.id}/assign-bed/`, when: (r) => !r.bed && r.status !== 'discharged', fields: [ref('bed', 'Bed', 'wards/beds', { filter: { status: 'available' } })], roles: ['hospital_admin', 'nurse', 'receptionist'] },
    { label: 'Start discharge', url: () => '/discharge/discharge-requests/initiate/', body: (r) => ({ admission: r.id }), when: (r) => r.status === 'admitted', roles: ['hospital_admin', 'doctor', 'nurse'] },
    { label: 'Create / refresh invoice', url: () => '/billing/invoices/generate-ipd/', body: (r) => ({ admission: r.id }), then: (res) => `/invoices/${res.id}`, roles: ['hospital_admin', 'billing_executive', 'accountant'] },
    { label: 'Patient record', kind: 'navigate', to: (r) => `/patients/${r.patient}/record`, roles: ['hospital_admin', 'doctor', 'nurse'] },
  ],
  'discharge/discharge-requests': [
    { label: 'Write / Edit Summary', kind: 'discharge_summary', when: (r) => r.status !== 'completed', roles: ['hospital_admin', 'doctor'] },
    { label: 'Approve', url: (r) => `/discharge/discharge-requests/${r.id}/approve/`, when: (r) => r.status === 'requested', roles: ['hospital_admin', 'doctor'] },
    { label: 'Clear & Complete', url: (r) => `/discharge/discharge-requests/${r.id}/finalize/`, when: (r) => r.status === 'doctor_approved', roles: ['hospital_admin', 'billing_executive'] },
    { label: 'Clear billing', url: (r) => `/discharge/discharge-requests/${r.id}/clear-billing/`, when: (r) => r.status === 'doctor_approved', roles: ['hospital_admin', 'billing_executive'] },
    { label: 'Waive & clear (admin)', danger: true, url: (r) => `/discharge/discharge-requests/${r.id}/clear-billing/`, body: (r, v) => ({ force: true, reason: v.reason }), when: (r) => r.status === 'doctor_approved', fields: [text('reason', 'Reason for waiver', { required: true })], roles: ['hospital_admin'] },
    { label: 'Complete discharge', url: (r) => `/discharge/discharge-requests/${r.id}/complete/`, when: (r) => r.status === 'billing_cleared', roles: ['hospital_admin', 'doctor', 'nurse'] },
    { label: 'Summary PDF', kind: 'pdf', url: (r) => `/discharge/discharge-requests/${r.id}/summary-pdf/`, filename: (r) => `discharge-${r.admission_no || r.id}.pdf`, roles: ['hospital_admin', 'doctor', 'nurse', 'billing_executive', 'receptionist', 'patient'] },
  ],
  'billing/invoices': [
    { label: 'Open', kind: 'navigate', to: (r) => `/invoices/${r.id}` },
    { label: 'PDF', kind: 'pdf', url: (r) => `/billing/invoices/${r.id}/pdf/` },
  ],
  'billing/payments': [{ label: 'Receipt PDF', kind: 'pdf', url: (r) => `/billing/payments/${r.id}/receipt/` }],
  'laboratory/lab-orders': [
    { label: 'Workbench', kind: 'navigate', to: (r) => `/lab/${r.id}`, roles: ['hospital_admin', 'lab_technician', 'doctor', 'nurse', 'patient'] },
    { label: 'Report PDF', kind: 'pdf', url: (r) => `/laboratory/lab-orders/${r.id}/pdf/`, when: (r) => r.status === 'verified' },
    { label: 'Assign technician', url: (r) => `/laboratory/lab-orders/${r.id}/assign/`, fields: [ref('technician', 'Technician', 'accounts/users', { filter: { role: 'lab_technician' } })], roles: ['hospital_admin', 'lab_technician'] },
  ],
  'radiology/radiology-orders': [
    { label: 'Finalise report', url: (r) => `/radiology/radiology-orders/${r.id}/finalize-report/`, when: (r) => r.status !== 'reported', roles: ['hospital_admin', 'lab_technician', 'doctor'] },
  ],
  'pharmacy/prescriptions': [
    { label: 'Dispense', kind: 'navigate', to: (r) => `/dispense?prescription=${r.id}`, when: (r) => ['issued', 'partially_dispensed'].includes(r.status), roles: ['hospital_admin', 'pharmacist'] },
  ],
  'inventory/purchase-orders': [
    { label: 'Place order', url: (r) => `/inventory/purchase-orders/${r.id}/status/`, body: () => ({ status: 'ordered' }), when: (r) => r.status === 'draft', roles: ['hospital_admin', 'inventory_manager'] },
    { label: 'Receive goods', kind: 'navigate', to: (r) => `/stock?po=${r.id}`, when: (r) => ['ordered', 'partially_received'].includes(r.status), roles: ['hospital_admin', 'inventory_manager'] },
    { label: 'Cancel PO', danger: true, url: (r) => `/inventory/purchase-orders/${r.id}/status/`, body: () => ({ status: 'cancelled' }), when: (r) => ['draft', 'ordered'].includes(r.status), roles: ['hospital_admin', 'inventory_manager'] },
  ],
  'emergency/emergency-cases': [
    { label: 'Triage', url: (r) => `/emergency/emergency-cases/${r.id}/triage/`, fields: [num('triage_level', 'Level (1-5)', { required: true }), num('pulse_bpm', 'Pulse'), num('spo2_percent', 'SpO₂ %'), text('notes', 'Notes')], roles: ['hospital_admin', 'doctor', 'nurse'], when: (r) => !['admitted', 'discharged', 'referred', 'deceased'].includes(r.status) },
    { label: 'Assign doctor', url: (r) => `/emergency/emergency-cases/${r.id}/assign-doctor/`, fields: [ref('doctor', 'Doctor', 'doctors/doctors')], roles: ['hospital_admin', 'doctor', 'nurse', 'receptionist'], when: (r) => r.status !== 'admitted' },
    { label: 'Allocate bed', url: (r) => `/emergency/emergency-cases/${r.id}/allocate-bed/`, fields: [ref('bed', 'Bed', 'wards/beds', { filter: { status: 'available' } })], roles: ['hospital_admin', 'doctor', 'nurse', 'receptionist'], when: (r) => r.status !== 'admitted' },
    { label: 'Admit to ward', url: (r) => `/emergency/emergency-cases/${r.id}/convert-to-admission/`, fields: [ref('patient', 'Registered patient (if unidentified)', 'patients/patients', { required: false }), text('provisional_diagnosis', 'Provisional diagnosis')], then: () => '/r/admissions/admissions', roles: ['hospital_admin', 'doctor', 'receptionist'], when: (r) => r.status !== 'admitted' },
  ],
  'operation_theatre/surgeries': [
    { label: 'Start', url: (r) => `/operation_theatre/surgeries/${r.id}/action/`, body: () => ({ action: 'start' }), when: (r) => ['scheduled', 'pre_op'].includes(r.status), roles: ['hospital_admin', 'doctor', 'nurse'] },
    { label: 'Complete', url: (r) => `/operation_theatre/surgeries/${r.id}/action/`, body: () => ({ action: 'complete' }), when: (r) => r.status === 'in_progress', roles: ['hospital_admin', 'doctor', 'nurse'] },
    { label: 'Postpone', url: (r) => `/operation_theatre/surgeries/${r.id}/action/`, body: () => ({ action: 'postpone' }), when: (r) => ['scheduled', 'pre_op'].includes(r.status), roles: ['hospital_admin', 'doctor'] },
    { label: 'Cancel', danger: true, url: (r) => `/operation_theatre/surgeries/${r.id}/action/`, body: () => ({ action: 'cancel' }), when: (r) => ['scheduled', 'pre_op'].includes(r.status), roles: ['hospital_admin', 'doctor'] },
  ],
  'patients/patients': [
    { label: 'Record', kind: 'navigate', to: (r) => `/patients/${r.id}/record`, roles: ['hospital_admin', 'doctor', 'nurse', 'patient'] },
    { label: 'Billing', kind: 'navigate', to: (r) => `/billing/patient?patient=${r.id}`, roles: ['hospital_admin', 'billing_executive', 'accountant', 'receptionist'] },
  ],
  'wards/beds': [
    { label: 'Complete cleaning', url: (r) => `/wards/beds/${r.id}/complete-cleaning/`, when: (r) => r.status === 'cleaning', roles: ['hospital_admin', 'nurse', 'receptionist'] },
  ],
};

/** Widgets shown on each role's dashboard (real list endpoints). */
export const DASHBOARD_WIDGETS = {
  doctor: [
    { title: 'Waiting patients (today)', endpoint: 'opd/opd-visits', params: () => ({ status: 'waiting', visit_date: new Date().toISOString().slice(0, 10) }), cols: ['token_number', 'patient_label', 'chief_complaint'], link: '/opd-queue' },
    { title: 'My admitted patients', endpoint: 'admissions/admissions', params: () => ({ status: 'admitted' }), cols: ['admission_no', 'patient_label', 'bed_label'], link: '/r/admissions/admissions' },
  ],
  nurse: [
    { title: 'Medications scheduled', endpoint: 'nursing/medication-administrations', params: () => ({ status: 'scheduled', ordering: 'scheduled_at' }), cols: ['scheduled_at', 'medicine_label', 'dose'], link: '/r/nursing/medication-administrations' },
    { title: 'Admitted patients', endpoint: 'admissions/admissions', params: () => ({ status: 'admitted' }), cols: ['patient_label', 'bed_label'], link: '/r/admissions/admissions' },
  ],
  receptionist: [
    { title: "Today's appointments", endpoint: 'appointments/appointments', params: () => ({ appointment_date: new Date().toISOString().slice(0, 10) }), cols: ['start_time', 'patient_label', 'doctor_label', 'status'], link: '/r/appointments/appointments' },
    { title: 'Emergency cases waiting', endpoint: 'emergency/emergency-cases', params: () => ({ status__in: 'waiting,triaged' }), cols: ['case_number', 'chief_complaint', 'triage_level'], link: '/r/emergency/emergency-cases' },
  ],
  pharmacist: [
    { title: 'Prescriptions to dispense', endpoint: 'pharmacy/prescriptions', params: () => ({ status__in: 'issued,partially_dispensed' }), cols: ['rx_number', 'patient_label', 'doctor_label'], link: '/dispense' },
  ],
  lab_technician: [
    { title: 'Open lab orders', endpoint: 'laboratory/lab-orders', params: () => ({ status__in: 'requested,sample_collected,in_progress,resulted', ordering: 'priority' }), cols: ['order_number', 'patient_label', 'priority', 'status'], link: '/r/laboratory/lab-orders' },
  ],
  billing_executive: [
    { title: 'Partially paid invoices', endpoint: 'billing/invoices', params: () => ({ status: 'partially_paid' }), cols: ['invoice_number', 'patient_label', 'balance_due'], link: '/r/billing/invoices' },
  ],
  accountant: [
    { title: 'Partially paid invoices', endpoint: 'billing/invoices', params: () => ({ status: 'partially_paid' }), cols: ['invoice_number', 'patient_label', 'balance_due'], link: '/r/billing/invoices' },
  ],
  inventory_manager: [
    { title: 'Open purchase orders', endpoint: 'inventory/purchase-orders', params: () => ({ status__in: 'ordered,partially_received' }), cols: ['po_number', 'supplier_label', 'status'], link: '/r/inventory/purchase-orders' },
  ],
  hr_manager: [
    { title: 'Pending leave requests', endpoint: 'staff/leave-requests', params: () => ({ status: 'pending' }), cols: ['employee_label', 'leave_type', 'start_date'], link: '/r/staff/leave-requests' },
  ],
  patient: [
    { title: 'My appointments', endpoint: 'appointments/appointments', params: () => ({ ordering: '-appointment_date' }), cols: ['appointment_date', 'start_time', 'doctor_label', 'status'], link: '/r/appointments/appointments' },
    { title: 'My invoices', endpoint: 'billing/invoices', params: () => ({}), cols: ['invoice_number', 'total_amount', 'balance_due', 'status'], link: '/r/billing/invoices' },
  ],
  hospital_admin: [
    { title: 'Currently admitted', endpoint: 'admissions/admissions', params: () => ({ status: 'admitted' }), cols: ['admission_no', 'patient_label', 'attending_doctor_label'], link: '/r/admissions/admissions' },
    { title: 'Outstanding invoices', endpoint: 'billing/invoices', params: () => ({ status: 'partially_paid' }), cols: ['invoice_number', 'patient_label', 'balance_due'], link: '/r/billing/invoices' },
  ],
  super_admin: [
    { title: 'Currently admitted', endpoint: 'admissions/admissions', params: () => ({ status: 'admitted' }), cols: ['admission_no', 'patient_label', 'attending_doctor_label'], link: '/r/admissions/admissions' },
    { title: 'Recent audit entries', endpoint: 'accounts/audit-logs', params: () => ({}), cols: ['created_at', 'action', 'entity'], link: '/r/accounts/audit-logs' },
  ],
};

export const QUICK_ACTIONS = {
  receptionist: [['Register patient', '/r/patients/patients'], ['Book appointment', '/book-appointment'], ['OPD queue', '/opd-queue'], ['Register emergency case', '/r/emergency/emergency-cases']],
  doctor: [['OPD queue', '/opd-queue'], ['Write consultation', '/r/opd/consultations'], ['Prescribe', '/prescribe'], ['Order lab test', '/r/laboratory/lab-orders']],
  nurse: [['Bed board', '/bed-board'], ['Record vitals', '/r/nursing/patient-vitals'], ['Medication administration', '/r/nursing/medication-administrations'], ['Nursing notes', '/r/nursing/nursing-notes']],
  pharmacist: [['Dispense', '/dispense'], ['Medicine batches', '/r/pharmacy/medicine-batches'], ['Medicines', '/r/pharmacy/medicines']],
  lab_technician: [['Lab orders', '/r/laboratory/lab-orders'], ['Test catalogue', '/r/laboratory/lab-tests'], ['Radiology orders', '/r/radiology/radiology-orders']],
  billing_executive: [['Invoices', '/r/billing/invoices'], ['Record payment', '/r/billing/payments'], ['Outstanding report', '/reports?report=outstanding']],
  accountant: [['Revenue report', '/reports?report=revenue'], ['Outstanding report', '/reports?report=outstanding'], ['Payments', '/r/billing/payments']],
  inventory_manager: [['Stock control', '/stock'], ['Purchase orders', '/r/inventory/purchase-orders'], ['Suppliers', '/r/inventory/suppliers']],
  hr_manager: [['Employees', '/r/staff/employee-profiles'], ['Attendance', '/r/staff/attendance'], ['Salary records', '/r/staff/salary-records']],
  patient: [['Book appointment', '/book-appointment'], ['My record', '/my-record']],
  hospital_admin: [['Reports', '/reports'], ['Users', '/r/accounts/users'], ['Bed board', '/bed-board'], ['Knowledge base', '/r/ai_assistant/knowledge-documents']],
  super_admin: [['Users', '/r/accounts/users'], ['Reports', '/reports'], ['Audit log', '/r/accounts/audit-logs']],
};
