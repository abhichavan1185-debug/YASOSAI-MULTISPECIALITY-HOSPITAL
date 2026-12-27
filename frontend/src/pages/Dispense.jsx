import { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { CheckCircle2, Pill } from 'lucide-react';
import api, { errorMessage } from '../services/api.js';
import { useToast } from '../context/ToastContext.jsx';
import ReferenceField from '../components/ReferenceField.jsx';
import { Alert, Badge, EmptyState, PageHeader } from '../components/ui.jsx';
import { money } from '../utils/format.js';

export default function Dispense() {
  const [params] = useSearchParams();
  const toast = useToast();
  const [rxId, setRxId] = useState(params.get('prescription') || '');
  const [rx, setRx] = useState(null);
  const [qty, setQty] = useState({});
  const [msg, setMsg] = useState(null);
  const [result, setResult] = useState(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    setRx(null);
    setQty({});
    setResult(null);
    if (rxId) {
      api
        .get(`/pharmacy/prescriptions/${rxId}/full/`)
        .then((r) => {
          setRx(r.data);
          setQty(Object.fromEntries(r.data.items.map((i) => [i.id, i.quantity - i.dispensed_quantity])));
        })
        .catch((e) => setMsg({ tone: 'danger', text: errorMessage(e) }));
    }
  }, [rxId]);

  const dispense = async () => {
    setMsg(null);
    setBusy(true);
    const lines = rx.items
      .map((i) => ({ prescription_item: i.id, quantity: Number(qty[i.id] || 0) }))
      .filter((l) => l.quantity > 0);
    try {
      const { data } = await api.post('/pharmacy/dispenses/create/', { prescription: rx.id, lines });
      setResult(data);
      const text = `Dispensed ${data.dispense_number}. Total ${money(data.total_amount)} added to patient's invoice.`;
      setMsg({ tone: 'success', text });
      toast.success(text);
      setRxId('');
    } catch (e) {
      setMsg({ tone: 'danger', text: errorMessage(e) });
    } finally {
      setBusy(false);
    }
  };

  return (
    <>
      <PageHeader
        title="Pharmacy Dispense"
        subtitle="First-expiry-first-out (FEFO) batch allocation; expired batches are automatically blocked."
      />
      {msg && <Alert tone={msg.tone}>{msg.text}</Alert>}

      <div className="card">
        <label className="field">
          <span>Find Issued / Partially Dispensed Prescription</span>
          <ReferenceField
            related="pharmacy/prescriptions"
            filter={{ status__in: 'issued,partially_dispensed' }}
            value={rxId}
            initialLabel={rxId ? `Prescription #${rxId}` : ''}
            onChange={(id) => setRxId(id)}
            placeholder="Search by RX number or patient name…"
          />
        </label>
      </div>

      {!rx && !result && (
        <div className="card">
          <EmptyState
            icon={Pill}
            title="Select a prescription above"
            hint="Choose an issued or partially dispensed prescription to review items and dispense stock."
          />
        </div>
      )}

      {rx && (
        <div className="card table-card">
          <div className="widget-head pad">
            <div>
              <h3 className="mono" style={{ margin: 0 }}>{rx.rx_number}</h3>
              <small className="muted">{rx.patient_label} · Prescribed by {rx.doctor_label}</small>
            </div>
            <Badge value={rx.status} />
          </div>
          <div className="table-scroll">
            <table className="table">
              <thead>
                <tr>
                  <th>Medicine</th>
                  <th>Dosage</th>
                  <th>Frequency</th>
                  <th>Prescribed</th>
                  <th>Already Dispensed</th>
                  <th>Dispense Now</th>
                </tr>
              </thead>
              <tbody>
                {rx.items.map((i) => (
                  <tr key={i.id}>
                    <td><strong>{i.medicine_label}</strong></td>
                    <td>{i.dosage}</td>
                    <td>{i.frequency}</td>
                    <td className="tabular">{i.quantity}</td>
                    <td className="tabular">{i.dispensed_quantity}</td>
                    <td>
                      <input
                        className="inline-input"
                        type="number"
                        min="0"
                        max={i.quantity - i.dispensed_quantity}
                        value={qty[i.id] ?? 0}
                        onChange={(e) => setQty({ ...qty, [i.id]: e.target.value })}
                      />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="form-actions pad">
            <button type="button" className="btn btn-primary" disabled={busy} onClick={dispense}>
              <CheckCircle2 size={15} /> {busy ? 'Dispensing…' : 'Confirm Dispense'}
            </button>
          </div>
        </div>
      )}
    </>
  );
}
