import { useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { CheckCircle2, Pill, Plus, Trash2 } from 'lucide-react';
import api, { errorMessage } from '../services/api.js';
import { useToast } from '../context/ToastContext.jsx';
import ReferenceField from '../components/ReferenceField.jsx';
import { Alert, PageHeader } from '../components/ui.jsx';

const blank = () => ({ medicine: '', label: '', dosage: '', frequency: '', duration_days: 5, quantity: 10, instructions: '' });

export default function Prescribe() {
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const toast = useToast();
  const [patient, setPatient] = useState(params.get('patient') || '');
  const [items, setItems] = useState([blank()]);
  const [notes, setNotes] = useState('');
  const [msg, setMsg] = useState(null);
  const [warnings, setWarnings] = useState([]);
  const [override, setOverride] = useState(false);
  const [busy, setBusy] = useState(false);

  const setItem = (i, patch) => setItems((s) => s.map((it, k) => (k === i ? { ...it, ...patch } : it)));
  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    setMsg(null);
    try {
      const body = {
        patient,
        notes,
        override_allergy: override,
        opd_visit: params.get('visit') || undefined,
        items: items.map(({ label, ...rest }) => rest),
      };
      const { data } = await api.post('/pharmacy/prescriptions/issue/', body);
      toast.success(`Prescription ${data.rx_number} issued.`);
      setMsg({ tone: 'success', text: `Prescription ${data.rx_number} issued.` });
      setTimeout(() => navigate('/r/pharmacy/prescriptions'), 800);
    } catch (err) {
      const w = err.response?.data?.allergy_warnings;
      if (w) {
        setWarnings(w);
        setMsg({ tone: 'danger', text: 'Possible allergy conflict — review warnings below.' });
      } else {
        setMsg({ tone: 'danger', text: errorMessage(err) });
      }
    } finally {
      setBusy(false);
    }
  };

  return (
    <>
      <PageHeader
        title="Write Prescription"
        subtitle="Patient allergies on file are checked automatically before issuing."
      >
        <button type="button" className="btn" onClick={() => navigate('/r/pharmacy/prescriptions')}>
          View Prescriptions
        </button>
      </PageHeader>

      {msg && <Alert tone={msg.tone}>{msg.text}</Alert>}
      {warnings.length > 0 && (
        <Alert tone="danger">
          <strong>Allergy conflict warnings</strong>
          <ul>
            {warnings.map((w) => (
              <li key={w}>{w}</li>
            ))}
          </ul>
          <label className="check" style={{ marginTop: '0.4rem' }}>
            <input type="checkbox" checked={override} onChange={(e) => setOverride(e.target.checked)} />
            I have reviewed these alerts and confirm the prescription is clinically appropriate.
          </label>
        </Alert>
      )}

      <form className="card" onSubmit={submit}>
        <div className="widget-head">
          <h3 style={{ display: 'flex', alignItems: 'center', gap: '0.45rem' }}>
            <Pill size={17} color="var(--secondary)" /> Prescription Order
          </h3>
          <span className="badge badge-neutral">{items.length} item{items.length === 1 ? '' : 's'}</span>
        </div>

        <label className="field" style={{ marginBottom: '1rem' }}>
          <span>Patient <b className="req">*</b></span>
          <ReferenceField
            related="patients/patients"
            value={patient}
            initialLabel={params.get('patient') ? `Patient #${params.get('patient')}` : ''}
            onChange={(id) => setPatient(id)}
            placeholder="Search patient by name, phone or patient ID…"
          />
        </label>

        <h4 style={{ marginBottom: '0.6rem' }}>Medicines</h4>
        {items.map((it, i) => (
          <div className="rx-row" key={i}>
            <label className="field">
              <span>Medicine</span>
              <ReferenceField
                related="pharmacy/medicines"
                value={it.medicine}
                initialLabel={it.label}
                onChange={(id, label) => setItem(i, { medicine: id, label })}
                placeholder="Search medicine…"
              />
            </label>
            <label className="field">
              <span>Dosage</span>
              <input value={it.dosage} onChange={(e) => setItem(i, { dosage: e.target.value })} placeholder="1 tablet" required />
            </label>
            <label className="field">
              <span>Frequency</span>
              <input value={it.frequency} onChange={(e) => setItem(i, { frequency: e.target.value })} placeholder="Twice daily" required />
            </label>
            <label className="field">
              <span>Days</span>
              <input type="number" min="1" value={it.duration_days} onChange={(e) => setItem(i, { duration_days: e.target.value })} />
            </label>
            <label className="field">
              <span>Qty</span>
              <input type="number" min="1" value={it.quantity} onChange={(e) => setItem(i, { quantity: e.target.value })} required />
            </label>
            <button
              type="button"
              className="icon-btn danger"
              disabled={items.length === 1}
              onClick={() => setItems(items.filter((_, k) => k !== i))}
              aria-label="Remove medicine"
            >
              <Trash2 size={16} />
            </button>
          </div>
        ))}

        <div style={{ marginBottom: '1rem' }}>
          <button type="button" className="btn btn-sm" onClick={() => setItems([...items, blank()])}>
            <Plus size={14} /> Add another medicine
          </button>
        </div>

        <label className="field">
          <span>Clinical Notes & Instructions</span>
          <textarea rows={2} value={notes} onChange={(e) => setNotes(e.target.value)} placeholder="e.g. Take after meals, avoid alcohol…" />
        </label>

        <div className="form-actions">
          <button type="submit" className="btn btn-primary" disabled={busy || !patient || items.some((i) => !i.medicine)}>
            <CheckCircle2 size={16} /> {busy ? 'Issuing…' : 'Issue Prescription'}
          </button>
        </div>
      </form>
    </>
  );
}
