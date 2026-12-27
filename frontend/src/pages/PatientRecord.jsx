import { useNavigate, useParams } from 'react-router-dom';
import { Activity, AlertTriangle, BedDouble, CalendarPlus, ClipboardList, Droplet, FileText, FlaskConical, Phone, Pill, ShieldAlert, Stethoscope } from 'lucide-react';
import api from '../services/api.js';
import useAsync from '../hooks/useAsync.js';
import { useAuth } from '../context/AuthContext.jsx';
import { Badge, EmptyState, ErrorState, Loading, PageHeader } from '../components/ui.jsx';
import { fmtDateTime, titleCase } from '../utils/format.js';

const ICONS = {
  opd_visit: Stethoscope,
  admission: BedDouble,
  laboratory: FlaskConical,
  radiology: Activity,
  prescription: Pill,
};

function initials(name) {
  return String(name || 'P').trim().split(/\s+/).slice(0, 2).map((s) => s[0]).join('').toUpperCase();
}

export function MyRecordRedirect() {
  const { user } = useAuth();
  const navigate = useNavigate();
  if (user.patient_record_id) {
    navigate(`/patients/${user.patient_record_id}/record`, { replace: true });
    return <Loading />;
  }
  return <ErrorState message="Your login is not linked to a patient record. Please contact the front desk." />;
}

export default function PatientRecord() {
  const { id } = useParams();
  const { hasRole } = useAuth();
  const navigate = useNavigate();
  const { data, loading, error, reload } = useAsync(() => api.get(`/medical_records/patient/${id}/timeline/`).then((r) => r.data), [id]);

  if (loading) return <Loading label="Loading patient clinical record…" />;
  if (error) return <ErrorState message={error} onRetry={reload} />;

  const { patient: p, allergies, history, timeline } = data;
  return (
    <>
      <PageHeader title="Electronic Medical Record" subtitle="Consolidated clinical history, allergies, and visit timeline">
        {hasRole('hospital_admin', 'receptionist', 'doctor') && (
          <button type="button" className="btn" onClick={() => navigate('/book-appointment')}>
            <CalendarPlus size={15} /> Book appointment
          </button>
        )}
        {hasRole('hospital_admin', 'doctor') && (
          <button type="button" className="btn btn-primary" onClick={() => navigate(`/prescribe?patient=${id}`)}>
            <Pill size={15} /> Write prescription
          </button>
        )}
        {hasRole('hospital_admin', 'billing_executive', 'accountant', 'receptionist') && (
          <button type="button" className="btn" onClick={() => navigate(`/billing/patient?patient=${id}`)}>
            Billing account
          </button>
        )}
      </PageHeader>

      <div className="patient-hero">
        <div className="patient-hero-main">
          <div className="patient-avatar">{initials(p.name)}</div>
          <div>
            <h2 style={{ margin: 0, fontSize: '1.25rem' }}>{p.name}</h2>
            <div className="patient-chips">
              <span className="meta-chip mono">{p.patient_id}</span>
              <span className="meta-chip">{p.age} yrs · {titleCase(p.gender)}</span>
              <span className="meta-chip"><Droplet size={12} color="var(--danger)" /> {p.blood_group || 'Unknown'}</span>
              {p.phone && <span className="meta-chip"><Phone size={12} /> {p.phone}</span>}
            </div>
          </div>
        </div>
        <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap' }}>
          <span className="badge badge-info">{timeline.length} Clinical Events</span>
          {allergies.length > 0 && <span className="badge badge-danger">{allergies.length} Known Allergies</span>}
        </div>
      </div>

      <div className="grid-2">
        <div className="card">
          <div className="widget-head">
            <h3 style={{ display: 'flex', alignItems: 'center', gap: '0.45rem' }}>
              <ShieldAlert size={17} color="var(--danger)" /> Allergies & Alerts
            </h3>
            <span className="badge badge-neutral">{allergies.length}</span>
          </div>
          {allergies.length === 0 ? (
            <p className="muted" style={{ margin: 0 }}>No known drug or food allergies recorded.</p>
          ) : (
            <ul className="plain">
              {allergies.map((a) => (
                <li key={a.allergen} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '0.5rem', padding: '0.45rem 0.65rem', borderRadius: 8, background: 'var(--surface-2)' }}>
                  <div>
                    <strong>{a.allergen}</strong>
                    {a.reaction && <div className="muted small">{a.reaction}</div>}
                  </div>
                  <Badge value={a.severity} />
                </li>
              ))}
            </ul>
          )}
        </div>

        <div className="card">
          <div className="widget-head">
            <h3 style={{ display: 'flex', alignItems: 'center', gap: '0.45rem' }}>
              <ClipboardList size={17} color="var(--secondary)" /> Medical History
            </h3>
            <span className="badge badge-neutral">{history.length}</span>
          </div>
          {history.length === 0 ? (
            <p className="muted" style={{ margin: 0 }}>No chronic conditions or past medical history recorded.</p>
          ) : (
            <ul className="plain">
              {history.map((h, i) => (
                <li key={i} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '0.5rem', padding: '0.45rem 0.65rem', borderRadius: 8, background: 'var(--surface-2)' }}>
                  <strong>{h.condition}</strong>
                  <span className="muted small">
                    {titleCase(h.kind)}
                    {h.since ? ` · since ${h.since}` : ''}
                  </span>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>

      <div className="card">
        <div className="widget-head">
          <h3>Clinical Event Timeline</h3>
          <span className="muted small">Chronological hospital interactions</span>
        </div>
        {timeline.length === 0 ? (
          <EmptyState title="No clinical events yet" hint="OPD visits, admissions, lab orders, and prescriptions will appear here." />
        ) : (
          <ol className="timeline">
            {timeline.map((e, i) => {
              const Icon = ICONS[e.kind] || FileText;
              return (
                <li key={i}>
                  <span className="tl-icon"><Icon size={15} /></span>
                  <div>
                    <strong>{e.title}</strong>
                    {e.detail && <p>{e.detail}</p>}
                    <small className="muted">
                      {fmtDateTime(e.at)}
                      {e.doctor ? ` · ${e.doctor}` : ''}
                    </small>
                  </div>
                </li>
              );
            })}
          </ol>
        )}
      </div>

      {hasRole('doctor', 'nurse', 'hospital_admin') && (
        <p className="muted small" style={{ display: 'flex', alignItems: 'center', gap: '0.35rem' }}>
          <AlertTriangle size={13} /> Access to this patient medical record is logged in the hospital audit trail.
        </p>
      )}
    </>
  );
}
