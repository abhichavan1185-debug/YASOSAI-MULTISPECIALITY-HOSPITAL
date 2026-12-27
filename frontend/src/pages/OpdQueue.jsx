import { useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { CheckCircle2, Clock, FileText, Pill, Play, RefreshCw, Stethoscope, Users } from 'lucide-react';
import api, { errorMessage } from '../services/api.js';
import useAsync from '../hooks/useAsync.js';
import { useToast } from '../context/ToastContext.jsx';
import { Alert, Badge, EmptyState, ErrorState, PageHeader, StatCard, TableSkeleton } from '../components/ui.jsx';
import { today } from '../utils/format.js';

export default function OpdQueue() {
  const [date, setDate] = useState(today());
  const [statusFilter, setStatusFilter] = useState('all');
  const [msg, setMsg] = useState(null);
  const navigate = useNavigate();
  const toast = useToast();
  const { data, loading, error, reload } = useAsync(() => api.get('/opd/queue/', { params: { date } }).then((r) => r.data), [date]);

  const act = async (id, verb) => {
    try {
      await api.post(`/opd/opd-visits/${id}/${verb}/`);
      setMsg(null);
      toast.success(verb === 'start' ? 'Consultation started.' : 'Consultation completed.');
      reload();
    } catch (e) {
      setMsg({ tone: 'danger', text: errorMessage(e) });
    }
  };

  const rows = data?.results || [];
  const counts = useMemo(() => {
    const c = { total: rows.length, waiting: 0, in_consultation: 0, completed: 0 };
    rows.forEach((r) => {
      if (r.status in c) c[r.status] += 1;
    });
    return c;
  }, [rows]);

  const filtered = statusFilter === 'all' ? rows : rows.filter((r) => r.status === statusFilter);

  return (
    <>
      <PageHeader title="OPD Queue" subtitle="Real-time token queue and consultation status by doctor">
        <input type="date" value={date} onChange={(e) => setDate(e.target.value)} aria-label="Queue date" />
        <button type="button" className="btn" onClick={reload} disabled={loading}>
          <RefreshCw size={15} className={loading ? 'spin' : ''} /> Refresh
        </button>
      </PageHeader>

      {msg && <Alert tone={msg.tone}>{msg.text}</Alert>}

      <div className="stat-grid">
        <StatCard label="Total Tokens" value={counts.total} icon={Users} />
        <StatCard label="Waiting" value={counts.waiting} tone="warning" icon={Clock} />
        <StatCard label="In Consultation" value={counts.in_consultation} tone="info" icon={Stethoscope} />
        <StatCard label="Completed" value={counts.completed} tone="success" icon={CheckCircle2} />
      </div>

      <div className="card table-card">
        <div className="table-toolbar">
          <div className="table-toolbar-left">
            {[
              ['all', `All (${counts.total})`],
              ['waiting', `Waiting (${counts.waiting})`],
              ['in_consultation', `In consultation (${counts.in_consultation})`],
              ['completed', `Completed (${counts.completed})`],
            ].map(([k, lbl]) => (
              <button
                key={k}
                type="button"
                className={`chip-btn ${statusFilter === k ? 'active' : ''}`}
                onClick={() => setStatusFilter(k)}
              >
                {lbl}
              </button>
            ))}
          </div>
        </div>

        {loading && !data ? (
          <TableSkeleton rows={5} cols={6} />
        ) : error ? (
          <ErrorState message={error} onRetry={reload} />
        ) : filtered.length === 0 ? (
          <EmptyState title="No OPD visits for this filter" hint="OPD tokens appear automatically after appointment check-in or walk-in registration." />
        ) : (
          <div className="table-scroll">
            <table className="table">
              <thead>
                <tr>
                  <th>Token</th>
                  <th>Patient</th>
                  <th>Doctor</th>
                  <th>Chief Complaint</th>
                  <th>Status</th>
                  <th className="actions-col">Actions</th>
                </tr>
              </thead>
              <tbody>
                {filtered.map((v) => (
                  <tr key={v.id}>
                    <td><strong className="mono">#{v.token_number}</strong></td>
                    <td><strong>{v.patient_label}</strong></td>
                    <td>{v.doctor_label}</td>
                    <td>{v.chief_complaint || <span className="muted">—</span>}</td>
                    <td><Badge value={v.status} /></td>
                    <td className="actions-col">
                      {v.status === 'waiting' && (
                        <button type="button" className="btn btn-sm btn-secondary" onClick={() => act(v.id, 'start')}>
                          <Play size={13} /> Start
                        </button>
                      )}
                      {v.status === 'in_consultation' && (
                        <>
                          <button type="button" className="btn btn-sm" onClick={() => navigate(`/prescribe?patient=${v.patient}&visit=${v.id}`)}>
                            <Pill size={13} /> Prescribe
                          </button>
                          <button type="button" className="btn btn-sm btn-primary" onClick={() => act(v.id, 'complete')}>
                            <CheckCircle2 size={13} /> Complete
                          </button>
                        </>
                      )}
                      <button type="button" className="btn btn-sm" onClick={() => navigate(`/patients/${v.patient}/record`)}>
                        <FileText size={13} /> Record
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </>
  );
}
