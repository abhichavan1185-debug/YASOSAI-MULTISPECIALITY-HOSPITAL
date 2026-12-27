import { useState } from 'react';
import { useParams } from 'react-router-dom';
import { CheckCircle2, FileText, FlaskConical, Save, TestTube } from 'lucide-react';
import api, { errorMessage, openProtectedPdf } from '../services/api.js';
import useAsync from '../hooks/useAsync.js';
import { useAuth } from '../context/AuthContext.jsx';
import { useToast } from '../context/ToastContext.jsx';
import { Alert, Badge, ErrorState, Loading, PageHeader } from '../components/ui.jsx';
import { titleCase } from '../utils/format.js';

const STEPS = ['requested', 'sample_collected', 'in_progress', 'resulted', 'verified'];

export default function LabWorkbench() {
  const { id } = useParams();
  const { hasRole } = useAuth();
  const toast = useToast();
  const tech = hasRole('hospital_admin', 'lab_technician');
  const { data, loading, error, reload } = useAsync(() => api.get(`/laboratory/lab-orders/${id}/results/`).then((r) => r.data), [id]);
  const [values, setValues] = useState({});
  const [msg, setMsg] = useState(null);

  if (loading && !data) return <Loading label="Loading laboratory workbench…" />;
  if (error) return <ErrorState message={error} onRetry={reload} />;
  const { order, parameters, results } = data;
  const byParam = Object.fromEntries(results.map((r) => [r.parameter, r]));
  const locked = ['verified', 'cancelled'].includes(order.status);
  const currentIdx = STEPS.indexOf(order.status);

  const call = async (fn, ok) => {
    try {
      await fn();
      setMsg({ tone: 'success', text: ok });
      toast.success(ok);
      setValues({});
      reload();
    } catch (e) {
      setMsg({ tone: 'danger', text: errorMessage(e) });
    }
  };

  const save = () => {
    const rows = parameters
      .flatMap((t) => t.parameters.map((p) => ({ order_item: t.order_item, parameter: p.id, value: values[p.id] ?? byParam[p.id]?.value ?? '' })))
      .filter((r) => String(r.value).trim() !== '');
    if (!rows.length) return setMsg({ tone: 'danger', text: 'Enter at least one result.' });
    call(() => api.post(`/laboratory/lab-orders/${id}/results/`, { results: rows }), 'Results saved.');
  };

  return (
    <>
      <PageHeader
        title={`Lab Order ${order.order_number}`}
        subtitle={`${order.patient_label} · Priority: ${titleCase(order.priority)}`}
      >
        <Badge value={order.status} />
        {tech && order.status === 'requested' && (
          <button type="button" className="btn btn-primary" onClick={() => call(() => api.post(`/laboratory/lab-orders/${id}/collect-sample/`), 'Sample recorded.')}>
            <TestTube size={15} /> Collect Sample
          </button>
        )}
        {tech && order.status === 'resulted' && (
          <button type="button" className="btn btn-primary" onClick={() => call(() => api.post(`/laboratory/lab-orders/${id}/verify/`), 'Results verified and released.')}>
            <CheckCircle2 size={15} /> Verify & Release
          </button>
        )}
        {order.status === 'verified' && (
          <button type="button" className="btn" onClick={() => openProtectedPdf(`/laboratory/lab-orders/${id}/pdf/`).catch((e) => setMsg({ tone: 'danger', text: errorMessage(e) }))}>
            <FileText size={15} /> Report PDF
          </button>
        )}
      </PageHeader>

      <div className="stepper">
        {STEPS.map((s, idx) => (
          <span key={s} className={`step-item ${idx < currentIdx ? 'done' : idx === currentIdx ? 'current' : ''}`}>
            {titleCase(s)}
          </span>
        ))}
      </div>

      {msg && <Alert tone={msg.tone}>{msg.text}</Alert>}
      {order.status === 'requested' && (
        <Alert tone="info">Collect the patient sample first before entering laboratory test results.</Alert>
      )}

      {parameters.map((t) => (
        <div className="card table-card" key={t.order_item}>
          <div className="widget-head pad">
            <h3 style={{ display: 'flex', alignItems: 'center', gap: '0.45rem' }}>
              <FlaskConical size={16} color="var(--secondary)" /> {t.test}
            </h3>
            <span className="muted small">{t.parameters.length} parameters</span>
          </div>
          <div className="table-scroll">
            <table className="table">
              <thead>
                <tr>
                  <th>Parameter</th>
                  <th>Result</th>
                  <th>Unit</th>
                  <th>Reference Range</th>
                  <th>Flag</th>
                </tr>
              </thead>
              <tbody>
                {t.parameters.map((p) => {
                  const r = byParam[p.id];
                  const editable = tech && !locked && ['sample_collected', 'in_progress', 'resulted'].includes(order.status);
                  return (
                    <tr key={p.id} className={r && ['high', 'low', 'critical'].includes(r.flag) ? 'row-alert' : ''}>
                      <td><strong>{p.name}</strong></td>
                      <td>
                        {editable ? (
                          <input
                            className="inline-input"
                            value={values[p.id] ?? r?.value ?? ''}
                            onChange={(e) => setValues({ ...values, [p.id]: e.target.value })}
                          />
                        ) : (
                          <span className="tabular strong">{r?.value ?? '—'}</span>
                        )}
                      </td>
                      <td className="muted">{p.unit || '—'}</td>
                      <td className="muted tabular">{p.reference_text || `${p.ref_low ?? ''} – ${p.ref_high ?? ''}`}</td>
                      <td>{r && r.flag !== 'n/a' ? <Badge value={r.flag} /> : '—'}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      ))}

      {tech && !locked && ['sample_collected', 'in_progress', 'resulted'].includes(order.status) && (
        <div className="form-actions">
          <button type="button" className="btn btn-primary" onClick={save}>
            <Save size={15} /> Save Results
          </button>
        </div>
      )}
    </>
  );
}
