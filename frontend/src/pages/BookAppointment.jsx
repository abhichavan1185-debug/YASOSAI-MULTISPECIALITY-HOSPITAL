import { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Calendar, CheckCircle2, Clock, Stethoscope, UserPlus } from 'lucide-react';
import api, { errorMessage } from '../services/api.js';
import { useAuth } from '../context/AuthContext.jsx';
import { useToast } from '../context/ToastContext.jsx';
import { Alert, EmptyState, Loading, PageHeader } from '../components/ui.jsx';
import ReferenceField from '../components/ReferenceField.jsx';
import { money, today } from '../utils/format.js';

export default function BookAppointment() {
  const { user } = useAuth();
  const toast = useToast();
  const navigate = useNavigate();
  const isPatient = user.role === 'patient';
  const [departments, setDepartments] = useState([]);
  const [doctors, setDoctors] = useState([]);
  const [form, setForm] = useState({ department: '', doctor: '', date: today(), patient: '', patientLabel: '', reason: '', appointment_type: 'new' });
  const [slots, setSlots] = useState(null);
  const [slot, setSlot] = useState(null);
  const [msg, setMsg] = useState(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    api.get('/departments/departments/', { params: { page_size: 200, is_active: true } })
      .then((r) => setDepartments(r.data.results || []))
      .catch(() => {});
  }, []);

  useEffect(() => {
    setDoctors([]);
    setForm((f) => ({ ...f, doctor: '' }));
    if (form.department) {
      api.get('/doctors/doctors/', { params: { department: form.department, is_available: true, page_size: 100 } })
        .then((r) => setDoctors(r.data.results || []))
        .catch(() => setDoctors([]));
    }
  }, [form.department]);

  useEffect(() => {
    setSlot(null);
    setSlots(null);
    if (form.doctor && form.date) {
      api.get('/appointments/slots/', { params: { doctor: form.doctor, date: form.date } })
        .then((r) => setSlots(r.data.slots || []))
        .catch((e) => setMsg({ tone: 'danger', text: errorMessage(e) }));
    }
  }, [form.doctor, form.date]);

  const doctor = doctors.find((d) => String(d.id) === String(form.doctor));

  const book = async () => {
    if (!slot) {
      setMsg({ tone: 'danger', text: 'Please select an appointment time slot.' });
      return;
    }
    setBusy(true);
    setMsg(null);
    try {
      await api.post('/appointments/appointments/', {
        patient: isPatient ? user.patient_record_id : form.patient,
        doctor: form.doctor,
        department: form.department,
        appointment_date: form.date,
        start_time: slot.start_time,
        end_time: slot.end_time,
        reason: form.reason,
        appointment_type: form.appointment_type,
      });
      toast.success('Appointment booked successfully!');
      setMsg({ tone: 'success', text: 'Appointment booked successfully!' });
      setTimeout(() => navigate('/r/appointments/appointments'), 900);
    } catch (e) {
      setMsg({ tone: 'danger', text: errorMessage(e) });
      setSlot(null);
      if (form.doctor && form.date) {
        api.get('/appointments/slots/', { params: { doctor: form.doctor, date: form.date } })
          .then((r) => setSlots(r.data.slots || []));
      }
    } finally {
      setBusy(false);
    }
  };

  const ready = slot && form.department && form.doctor && (isPatient || form.patient);
  const availableSlotsCount = slots ? slots.filter((s) => s.available).length : 0;

  return (
    <>
      <PageHeader
        title="Book an Appointment"
        subtitle="Select patient, department, specialist doctor, and a live available slot"
      >
        <button type="button" className="btn" onClick={() => navigate('/r/appointments/appointments')}>
          All Appointments
        </button>
      </PageHeader>

      {msg && <Alert tone={msg.tone}>{msg.text}</Alert>}
      {isPatient && !user.patient_record_id && (
        <Alert tone="danger">Your login is not linked to a patient record. Please contact the front desk.</Alert>
      )}

      <div className="grid-2" style={{ alignItems: 'start' }}>
        <div className="card">
          <div className="widget-head">
            <h3 style={{ display: 'flex', alignItems: 'center', gap: '0.45rem' }}>
              <Stethoscope size={17} color="var(--secondary)" /> Consultation Details
            </h3>
          </div>
          <div className="form-grid">
            {!isPatient && (
              <div className="field form-wide">
                <label>
                  <span>Patient <b className="req">*</b></span>
                  <ReferenceField
                    related="patients/patients"
                    value={form.patient}
                    initialLabel={form.patientLabel}
                    onChange={(id, label) => setForm((f) => ({ ...f, patient: id, patientLabel: label }))}
                    placeholder="Search patient by name, phone or patient ID…"
                  />
                </label>
                <div style={{ marginTop: '0.25rem', fontSize: '0.8rem' }}>
                  {form.patient ? (
                    <span className="badge badge-success">Selected: {form.patientLabel || `#${form.patient}`}</span>
                  ) : (
                    <span className="muted">
                      New patient?{' '}
                      <Link to="/r/patients/patients" className="link">
                        <UserPlus size={13} /> Register patient first
                      </Link>
                    </span>
                  )}
                </div>
              </div>
            )}

            <label className="field">
              <span>Department <b className="req">*</b></span>
              <select value={form.department} onChange={(e) => setForm({ ...form, department: e.target.value })}>
                <option value="">Select department…</option>
                {departments.map((d) => (
                  <option key={d.id} value={d.id}>{d.name}</option>
                ))}
              </select>
            </label>

            <label className="field">
              <span>Doctor <b className="req">*</b></span>
              <select
                value={form.doctor}
                onChange={(e) => setForm({ ...form, doctor: e.target.value })}
                disabled={!form.department}
              >
                <option value="">
                  {!form.department
                    ? 'Select department first…'
                    : doctors.length === 0
                    ? 'No doctors available'
                    : 'Select doctor…'}
                </option>
                {doctors.map((d) => (
                  <option key={d.id} value={d.id}>{d._label}</option>
                ))}
              </select>
            </label>

            <label className="field">
              <span>Appointment Date <b className="req">*</b></span>
              <input
                type="date"
                min={today()}
                value={form.date}
                onChange={(e) => setForm({ ...form, date: e.target.value })}
              />
            </label>

            <label className="field">
              <span>Consultation Type</span>
              <select
                value={form.appointment_type}
                onChange={(e) => setForm({ ...form, appointment_type: e.target.value })}
              >
                <option value="new">New consultation</option>
                <option value="follow_up">Follow-up</option>
              </select>
            </label>

            <label className="field form-wide">
              <span>Reason / Chief Symptoms</span>
              <input
                placeholder="e.g. Fever, chest pain, routine follow-up…"
                value={form.reason}
                onChange={(e) => setForm({ ...form, reason: e.target.value })}
              />
            </label>

            {doctor && (
              <div className="form-wide card card-subtle" style={{ margin: 0, padding: '0.75rem 0.9rem' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', flexWrap: 'wrap', gap: '0.5rem', fontSize: '0.84rem' }}>
                  <span>New Consultation: <strong className="tabular">{money(doctor.consultation_fee)}</strong></span>
                  <span>Follow-up Fee: <strong className="tabular">{money(doctor.follow_up_fee)}</strong></span>
                </div>
              </div>
            )}
          </div>
        </div>

        <div className="card">
          <div className="widget-head">
            <h3 style={{ display: 'flex', alignItems: 'center', gap: '0.45rem' }}>
              <Clock size={17} color="var(--secondary)" /> Live Time Slots
            </h3>
            {slots && (
              <span className={`badge ${availableSlotsCount > 0 ? 'badge-success' : 'badge-warning'}`}>
                {availableSlotsCount} Available
              </span>
            )}
          </div>

          {!form.doctor ? (
            <EmptyState
              icon={Calendar}
              title="Choose a doctor to view slots"
              hint="Select a department and doctor on the left to load real-time appointment availability."
            />
          ) : slots === null ? (
            <Loading label="Loading doctor's schedule…" />
          ) : slots.length === 0 ? (
            <EmptyState
              icon={Calendar}
              title="No schedule on this date"
              hint="The selected doctor has no schedule or is on leave. Try picking another date."
            />
          ) : (
            <>
              <p className="muted small" style={{ marginBottom: '0.85rem' }}>
                {availableSlotsCount > 0
                  ? 'Select an available slot below. Booked or past slots are automatically disabled.'
                  : 'All slots for this date are booked or have passed. Please choose a future date.'}
              </p>
              <div className="slots">
                {slots.map((s) => (
                  <button
                    type="button"
                    key={s.start_time}
                    disabled={!s.available}
                    className={`slot ${slot?.start_time === s.start_time ? 'selected' : ''}`}
                    onClick={() => setSlot(s)}
                    title={s.available ? 'Click to select' : 'Slot booked or passed'}
                  >
                    {s.start_time.slice(0, 5)}
                  </button>
                ))}
              </div>
              <div className="form-actions" style={{ borderTop: '1px solid var(--border)', paddingTop: '0.9rem' }}>
                <button
                  type="button"
                  className="btn btn-primary btn-block"
                  disabled={!ready || busy}
                  onClick={book}
                >
                  <CheckCircle2 size={16} />
                  {busy
                    ? 'Confirming booking…'
                    : slot
                    ? `Confirm Appointment at ${slot.start_time.slice(0, 5)}`
                    : 'Select a slot to book'}
                </button>
              </div>
            </>
          )}
        </div>
      </div>
    </>
  );
}
