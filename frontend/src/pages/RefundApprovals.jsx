import { useState } from 'react';
import { CheckCircle2, Plus, RefreshCw, RotateCcw, XCircle } from 'lucide-react';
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
import { fmtDateTime, money, titleCase } from '../utils/format.js';

export default function RefundApprovals() {
  const { hasRole } = useAuth();
  const toast = useToast();
  const canApprove = hasRole('hospital_admin', 'billing_executive', 'accountant');
  const canRequest = hasRole('hospital_admin', 'billing_executive', 'accountant', 'receptionist');

  const [statusFilter, setStatusFilter] = useState('all');
  const [modal, setModal] = useState(null); // 'new' | { kind: 'approve'|'reject', req }
  const [form, setForm] = useState({});
  const [msg, setMsg] = useState(null);
  const [busy, setBusy] = useState(false);

  const { data, loading, error, reload } = useAsync(
    () => api.get('/billing/refund-requests/', { params: { page_size: 100 } }).then((r) => r.data.results || []),
    []
  );

  const rows = data || [];
  const filtered = statusFilter === 'all' ? rows : rows.filter((r) => r.status === statusFilter);

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    setMsg(null);
    try {
      if (modal === 'new') {
        await api.post('/billing/refund-requests/', form);
        toast.success('Refund request submitted.');
      } else if (modal.kind === 'approve') {
        await api.post(`/billing/refund-requests/${modal.req.id}/approve/`, { review_notes: form.review_notes || '' });
        toast.success('Refund approved and payout receipt recorded.');
      } else if (modal.kind === 'reject') {
        await api.post(`/billing/refund-requests/${modal.req.id}/reject/`, { review_notes: form.review_notes });
        toast.success('Refund request rejected.');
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
      <PageHeader
        title="Refund Requests & Approvals"
        subtitle="Dual-control refund workflow with server-side paid balance verification and audit logs"
      >
        {canRequest && (
          <button type="button" className="btn btn-primary" onClick={() => { setForm({ method: 'bank_transfer' }); setModal('new'); }}>
            <Plus size={15} /> New Refund Request
          </button>
        )}
        <button type="button" className="btn" onClick={reload}>
          <RefreshCw size={15} /> Refresh
        </button>
      </PageHeader>

      {msg && <Alert tone={msg.tone}>{msg.text}</Alert>}

      <div className="stat-grid">
        <StatCard label="Total Requests" value={rows.length} icon={RotateCcw} />
        <StatCard label="Awaiting Approval" value={rows.filter((r) => r.status === 'requested').length} tone="warning" />
        <StatCard label="Processed" value={rows.filter((r) => r.status === 'processed').length} tone="success" />
        <StatCard label="Rejected" value={rows.filter((r) => r.status === 'rejected').length} tone="danger" />
      </div>

      <div className="card table-card">
        <div className="table-toolbar">
          <div className="table-toolbar-left">
            {['all', 'requested', 'processed', 'rejected'].map((st) => (
              <button
                key={st}
                type="button"
                className={`chip-btn ${statusFilter === st ? 'active' : ''}`}
                onClick={() => setStatusFilter(st)}
              >
                {titleCase(st)}
              </button>
            ))}
          </div>
        </div>

        {loading && !data ? (
          <TableSkeleton rows={5} cols={7} />
        ) : error ? (
          <ErrorState message={error} onRetry={reload} />
        ) : filtered.length === 0 ? (
          <EmptyState icon={RotateCcw} title="No refund requests" hint="Refund requests appear here when created from Billing or Patient Billing Console." />
        ) : (
          <div className="table-scroll">
            <table className="table">
              <thead>
                <tr>
                  <th>Refund #</th>
                  <th>Patient</th>
                  <th>Invoice</th>
                  <th>Method</th>
                  <th>Amount</th>
                  <th>Reason</th>
                  <th>Status</th>
                  <th>Requested</th>
                  <th className="actions-col">Actions</th>
                </tr>
              </thead>
              <tbody>
                {filtered.map((r) => (
                  <tr key={r.id}>
                    <td className="mono strong">{r.refund_number}</td>
                    <td>{r.patient_label || `#${r.patient}`}</td>
                    <td className="mono">{r.invoice_label || `#${r.invoice}`}</td>
                    <td>{titleCase(r.method)}</td>
                    <td className="tabular strong">{money(r.amount)}</td>
                    <td>{r.reason}</td>
                    <td><Badge value={r.status} /></td>
                    <td className="muted">{fmtDateTime(r.created_at)}</td>
                    <td className="actions-col">
                      {r.status === 'requested' && canApprove && (
                        <>
                          <button
                            type="button"
                            className="btn btn-sm btn-primary"
                            onClick={() => { setForm({ review_notes: '' }); setModal({ kind: 'approve', req: r }); }}
                          >
                            <CheckCircle2 size={13} /> Approve & Process
                          </button>
                          <button
                            type="button"
                            className="btn btn-sm btn-danger-outline"
                            onClick={() => { setForm({ review_notes: '' }); setModal({ kind: 'reject', req: r }); }}
                          >
                            <XCircle size={13} /> Reject
                          </button>
                        </>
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
          title={
            modal === 'new'
              ? 'Submit Refund Request'
              : modal.kind === 'approve'
              ? `Approve & Process ${modal.req.refund_number}`
              : `Reject ${modal.req.refund_number}`
          }
          onClose={() => setModal(null)}
        >
          <form onSubmit={submit} className="form-grid">
            {modal === 'new' ? (
              <>
                <div className="field form-wide">
                  <span>Patient <b className="req">*</b></span>
                  <ReferenceField related="patients/patients" value={form.patient || ''} onChange={(id) => setForm({ ...form, patient: id })} />
                </div>
                <div className="field form-wide">
                  <span>Invoice <b className="req">*</b></span>
                  <ReferenceField
                    related="billing/invoices"
                    filter={form.patient ? { patient: form.patient } : undefined}
                    value={form.invoice || ''}
                    onChange={(id) => setForm({ ...form, invoice: id })}
                  />
                </div>
                <label className="field">
                  <span>Amount (₹) <b className="req">*</b></span>
                  <input type="number" step="0.01" min="0.01" required value={form.amount || ''} onChange={(e) => setForm({ ...form, amount: e.target.value })} />
                </label>
                <label className="field">
                  <span>Payout Method</span>
                  <select value={form.method || 'bank_transfer'} onChange={(e) => setForm({ ...form, method: e.target.value })}>
                    <option value="bank_transfer">Bank Transfer</option>
                    <option value="upi">UPI</option>
                    <option value="cash">Cash</option>
                    <option value="cheque">Cheque</option>
                  </select>
                </label>
                <label className="field form-wide">
                  <span>Reason <b className="req">*</b></span>
                  <input required value={form.reason || ''} onChange={(e) => setForm({ ...form, reason: e.target.value })} />
                </label>
              </>
            ) : (
              <>
                <p className="form-wide muted" style={{ margin: 0 }}>
                  {modal.kind === 'approve'
                    ? `Approving will immediately record a verified refund payment of ${money(modal.req.amount)} against invoice ${modal.req.invoice_label || `#${modal.req.invoice}`}.`
                    : `Provide a reason for rejecting refund request ${modal.req.refund_number}.`}
                </p>
                <label className="field form-wide">
                  <span>Review Notes {modal.kind === 'reject' && <b className="req">*</b>}</span>
                  <input required={modal.kind === 'reject'} value={form.review_notes || ''} onChange={(e) => setForm({ ...form, review_notes: e.target.value })} />
                </label>
              </>
            )}

            <div className="form-actions form-wide">
              <button type="button" className="btn" onClick={() => setModal(null)}>Cancel</button>
              <button type="submit" className={`btn ${modal?.kind === 'reject' ? 'btn-danger' : 'btn-primary'}`} disabled={busy}>
                {busy ? 'Processing…' : 'Confirm'}
              </button>
            </div>
          </form>
        </Modal>
      )}
    </>
  );
}
