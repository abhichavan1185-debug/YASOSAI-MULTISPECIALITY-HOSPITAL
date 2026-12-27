import { useState } from 'react';
import { CheckCircle2, Plus, RefreshCw, Wrench } from 'lucide-react';
import api, { errorMessage } from '../services/api.js';
import useAsync from '../hooks/useAsync.js';
import { useAuth } from '../context/AuthContext.jsx';
import { useToast } from '../context/ToastContext.jsx';
import ReferenceField from '../components/ReferenceField.jsx';
import {
  Alert,
  Badge,
  EmptyState,
  ErrorState,
  Modal,
  PageHeader,
  StatCard,
  TableSkeleton,
} from '../components/ui.jsx';
import { fmtDateTime, titleCase } from '../utils/format.js';

export default function WardMaintenance() {
  const { hasRole } = useAuth();
  const toast = useToast();
  const canEdit = hasRole('hospital_admin', 'nurse');
  const [filter, setFilter] = useState('all');
  const [modal, setModal] = useState(null); // 'new' | { kind: 'complete', row }
  const [form, setForm] = useState({});
  const [msg, setMsg] = useState(null);
  const [busy, setBusy] = useState(false);

  const { data, loading, error, reload } = useAsync(
    () => api.get('/wards/maintenance-logs/', { params: { page_size: 100 } }).then((r) => r.data.results || []),
    []
  );

  const rows = data || [];
  const visible = filter === 'all' ? rows : rows.filter((r) => r.status === filter);

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    setMsg(null);
    try {
      if (modal === 'new') {
        await api.post(`/wards/beds/${form.bed}/mark-maintenance/`, {
          reason: form.reason,
          expected_completion: form.expected_completion || null,
        });
        toast.success('Bed placed under maintenance.');
      } else if (modal.kind === 'complete') {
        await api.post(`/wards/beds/${modal.row.bed}/complete-maintenance/`, {
          resolution_notes: form.resolution_notes || 'Completed',
        });
        toast.success('Maintenance completed and bed marked available.');
      }
      setModal(null);
      setForm({});
      reload();
    } catch (e2) {
      setMsg({ tone: 'danger', text: errorMessage(e2) });
    } finally {
      setBusy(false);
    }
  };

  return (
    <>
      <PageHeader title="Ward & Bed Maintenance" subtitle="Track bed engineering tickets, downtime, and authorized return-to-service">
        {canEdit && (
          <button type="button" className="btn btn-primary" onClick={() => { setForm({}); setModal('new'); }}>
            <Plus size={15} /> Report Maintenance
          </button>
        )}
        <button type="button" className="btn" onClick={reload}>
          <RefreshCw size={15} /> Refresh
        </button>
      </PageHeader>

      {msg && <Alert tone={msg.tone}>{msg.text}</Alert>}

      <div className="stat-grid">
        <StatCard label="Total Tickets" value={rows.length} icon={Wrench} />
        <StatCard label="Open / In Maintenance" value={rows.filter((r) => r.status === 'open').length} tone="warning" />
        <StatCard label="Completed" value={rows.filter((r) => r.status === 'completed').length} tone="success" />
      </div>

      <div className="card table-card">
        <div className="table-toolbar">
          <div className="table-toolbar-left">
            {['all', 'open', 'completed'].map((st) => (
              <button key={st} type="button" className={`chip-btn ${filter === st ? 'active' : ''}`} onClick={() => setFilter(st)}>
                {titleCase(st)}
              </button>
            ))}
          </div>
        </div>

        {loading && !data ? (
          <TableSkeleton rows={5} cols={6} />
        ) : error ? (
          <ErrorState message={error} onRetry={reload} />
        ) : visible.length === 0 ? (
          <EmptyState icon={Wrench} title="No maintenance logs" hint="Beds placed under maintenance appear here with full resolution history." />
        ) : (
          <div className="table-scroll">
            <table className="table">
              <thead>
                <tr>
                  <th>Bed</th>
                  <th>Reason</th>
                  <th>Status</th>
                  <th>Reported By</th>
                  <th>Started</th>
                  <th>Completed</th>
                  <th>Resolution Notes</th>
                  <th className="actions-col">Actions</th>
                </tr>
              </thead>
              <tbody>
                {visible.map((r) => (
                  <tr key={r.id}>
                    <td><strong>{r.bed_label || `#${r.bed}`}</strong></td>
                    <td>{r.reason}</td>
                    <td><Badge value={r.status} tone={r.status === 'open' ? 'warning' : 'success'} /></td>
                    <td>{r.reported_by_label || 'Staff'}</td>
                    <td className="muted">{fmtDateTime(r.started_at)}</td>
                    <td className="muted">{fmtDateTime(r.completed_at)}</td>
                    <td>{r.resolution_notes || '—'}</td>
                    <td className="actions-col">
                      {r.status === 'open' && canEdit && (
                        <button
                          type="button"
                          className="btn btn-sm btn-primary"
                          onClick={() => { setForm({ resolution_notes: '' }); setModal({ kind: 'complete', row: r }); }}
                        >
                          <CheckCircle2 size={13} /> Complete
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {modal && (
        <Modal
          title={modal === 'new' ? 'Place Bed Under Maintenance' : `Complete Maintenance — ${modal.row.bed_label}`}
          onClose={() => setModal(null)}
        >
          <form onSubmit={submit} className="form-grid">
            {modal === 'new' ? (
              <>
                <div className="field form-wide">
                  <span>Available / Cleaning Bed <b className="req">*</b></span>
                  <ReferenceField related="wards/beds" filter={{ status: 'available' }} value={form.bed || ''} onChange={(id) => setForm({ ...form, bed: id })} />
                </div>
                <label className="field form-wide">
                  <span>Reason <b className="req">*</b></span>
                  <input required value={form.reason || ''} onChange={(e) => setForm({ ...form, reason: e.target.value })} placeholder="e.g. Suction line maintenance" />
                </label>
                <label className="field form-wide">
                  <span>Expected Completion</span>
                  <input type="datetime-local" value={form.expected_completion || ''} onChange={(e) => setForm({ ...form, expected_completion: e.target.value })} />
                </label>
              </>
            ) : (
              <label className="field form-wide">
                <span>Resolution Notes</span>
                <input value={form.resolution_notes || ''} onChange={(e) => setForm({ ...form, resolution_notes: e.target.value })} placeholder="Describe completed work…" />
              </label>
            )}
            <div className="form-actions form-wide">
              <button type="button" className="btn" onClick={() => setModal(null)}>Cancel</button>
              <button type="submit" className="btn btn-primary" disabled={busy}>Confirm</button>
            </div>
          </form>
        </Modal>
      )}
    </>
  );
}
