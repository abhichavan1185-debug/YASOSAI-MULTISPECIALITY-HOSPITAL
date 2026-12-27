import { useState } from 'react';
import { Building2, CheckCircle2, Plus, RefreshCw, Send, ShieldCheck, XCircle } from 'lucide-react';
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
  Tabs,
} from '../components/ui.jsx';
import { fmtDateTime, money, titleCase } from '../utils/format.js';

export default function InsuranceClaims() {
  const { hasRole } = useAuth();
  const toast = useToast();
  const canReview = hasRole('hospital_admin', 'billing_executive', 'accountant');
  const canCreate = hasRole('hospital_admin', 'billing_executive', 'accountant', 'receptionist');

  const [tab, setTab] = useState('claims');
  const [statusFilter, setStatusFilter] = useState('all');
  const [modal, setModal] = useState(null); // 'new_claim' | 'new_company' | { kind, claim }
  const [form, setForm] = useState({});
  const [msg, setMsg] = useState(null);
  const [busy, setBusy] = useState(false);

  const claims = useAsync(() => api.get('/billing/insurance-claims/', { params: { page_size: 100 } }).then((r) => r.data.results || []), []);
  const companies = useAsync(() => api.get('/billing/insurance-companies/', { params: { page_size: 100 } }).then((r) => r.data.results || []), []);

  const reloadAll = () => {
    claims.reload();
    companies.reload();
  };

  const runAction = async (claim, endpoint, body = {}, okText = 'Updated.') => {
    setBusy(true);
    setMsg(null);
    try {
      await api.post(`/billing/insurance-claims/${claim.id}/${endpoint}/`, body);
      toast.success(okText);
      setModal(null);
      setForm({});
      reloadAll();
    } catch (e) {
      setMsg({ tone: 'danger', text: errorMessage(e) });
    } finally {
      setBusy(false);
    }
  };

  const submitForm = async (e) => {
    e.preventDefault();
    setBusy(true);
    setMsg(null);
    try {
      if (modal === 'new_claim') {
        await api.post('/billing/insurance-claims/', form);
        toast.success('Insurance claim created as draft.');
      } else if (modal === 'new_company') {
        await api.post('/billing/insurance-companies/', form);
        toast.success('Insurance / corporate payer added.');
      } else if (modal?.kind === 'approve') {
        await runAction(modal.claim, 'approve', { approved_amount: form.approved_amount, remarks: form.remarks || '' }, 'Claim approved.');
        return;
      } else if (modal?.kind === 'reject') {
        await runAction(modal.claim, 'reject', { remarks: form.remarks }, 'Claim rejected.');
        return;
      } else if (modal?.kind === 'settle') {
        await runAction(modal.claim, 'settle', { settled_amount: form.settled_amount, reference: form.reference || '' }, 'Claim settled and payment posted to invoice.');
        return;
      }
      setModal(null);
      setForm({});
      reloadAll();
    } catch (e2) {
      setMsg({ tone: 'danger', text: errorMessage(e2) });
    } finally {
      setBusy(false);
    }
  };

  const rows = claims.data || [];
  const filtered = statusFilter === 'all' ? rows : rows.filter((c) => c.status === statusFilter);
  const totalClaimed = rows.reduce((s, c) => s + Number(c.claim_amount || 0), 0);
  const totalSettled = rows.reduce((s, c) => s + Number(c.settled_amount || 0), 0);

  return (
    <>
      <PageHeader
        title="Insurance & Corporate Billing"
        subtitle="Manage TPA / corporate payers, policy claims, approvals, and settlements"
      >
        {canCreate && (
          <button type="button" className="btn btn-primary" onClick={() => { setForm({}); setModal('new_claim'); }}>
            <Plus size={15} /> New Claim
          </button>
        )}
        {canReview && (
          <button type="button" className="btn" onClick={() => { setForm({ payer_type: 'insurance', is_active: true }); setModal('new_company'); }}>
            <Building2 size={15} /> Add Payer / TPA
          </button>
        )}
        <button type="button" className="btn" onClick={reloadAll}>
          <RefreshCw size={15} /> Refresh
        </button>
      </PageHeader>

      {msg && <Alert tone={msg.tone}>{msg.text}</Alert>}

      <div className="stat-grid">
        <StatCard label="Total Claims" value={rows.length} icon={ShieldCheck} />
        <StatCard label="Pending / Review" value={rows.filter((c) => ['draft', 'submitted', 'under_review'].includes(c.status)).length} tone="warning" />
        <StatCard label="Total Claimed" value={money(totalClaimed)} tone="info" />
        <StatCard label="Total Settled" value={money(totalSettled)} tone="success" />
      </div>

      <Tabs
        active={tab}
        onChange={setTab}
        items={[
          { key: 'claims', label: 'Claims Tracker', icon: ShieldCheck, count: rows.length },
          { key: 'companies', label: 'Insurance & Corporate Payers', icon: Building2, count: companies.data?.length },
        ]}
      />

      {tab === 'claims' && (
        <div className="card table-card">
          <div className="table-toolbar">
            <div className="table-toolbar-left">
              {['all', 'draft', 'submitted', 'under_review', 'approved', 'partially_approved', 'settled', 'rejected'].map((st) => (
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

          {claims.loading && !claims.data ? (
            <TableSkeleton rows={5} cols={7} />
          ) : claims.error ? (
            <ErrorState message={claims.error} onRetry={claims.reload} />
          ) : filtered.length === 0 ? (
            <EmptyState icon={ShieldCheck} title="No insurance claims" hint="Create a claim linked to an invoice and insurance/corporate payer." />
          ) : (
            <div className="table-scroll">
              <table className="table">
                <thead>
                  <tr>
                    <th>Claim #</th>
                    <th>Patient</th>
                    <th>Invoice</th>
                    <th>Company</th>
                    <th>Policy #</th>
                    <th>Claimed</th>
                    <th>Approved</th>
                    <th>Settled</th>
                    <th>Status</th>
                    <th className="actions-col">Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {filtered.map((c) => (
                    <tr key={c.id}>
                      <td className="mono strong">{c.claim_number}</td>
                      <td>{c.patient_label || `#${c.patient}`}</td>
                      <td className="mono">{c.invoice_label || `#${c.invoice}`}</td>
                      <td>{c.insurance_company_label || `#${c.insurance_company}`}</td>
                      <td className="mono">{c.policy_number}</td>
                      <td className="tabular">{money(c.claim_amount)}</td>
                      <td className="tabular">{money(c.approved_amount)}</td>
                      <td className="tabular strong" style={{ color: 'var(--success)' }}>{money(c.settled_amount)}</td>
                      <td><Badge value={c.status} /></td>
                      <td className="actions-col">
                        {c.status === 'draft' && canCreate && (
                          <button type="button" className="btn btn-sm btn-secondary" onClick={() => runAction(c, 'submit', {}, 'Claim submitted.')}>
                            <Send size={13} /> Submit
                          </button>
                        )}
                        {c.status === 'submitted' && canReview && (
                          <button type="button" className="btn btn-sm" onClick={() => runAction(c, 'review', {}, 'Claim moved to review.')}>
                            Review
                          </button>
                        )}
                        {['submitted', 'under_review'].includes(c.status) && canReview && (
                          <>
                            <button
                              type="button"
                              className="btn btn-sm btn-primary"
                              onClick={() => {
                                setForm({ approved_amount: c.claim_amount, remarks: '' });
                                setModal({ kind: 'approve', claim: c });
                              }}
                            >
                              <CheckCircle2 size={13} /> Approve
                            </button>
                            <button
                              type="button"
                              className="btn btn-sm btn-danger-outline"
                              onClick={() => {
                                setForm({ remarks: '' });
                                setModal({ kind: 'reject', claim: c });
                              }}
                            >
                              <XCircle size={13} /> Reject
                            </button>
                          </>
                        )}
                        {['approved', 'partially_approved'].includes(c.status) && canReview && (
                          <button
                            type="button"
                            className="btn btn-sm btn-primary"
                            onClick={() => {
                              setForm({ settled_amount: c.approved_amount, reference: c.claim_number });
                              setModal({ kind: 'settle', claim: c });
                            }}
                          >
                            Settle & Post Payment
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
      )}

      {tab === 'companies' && (
        <div className="card table-card">
          {companies.loading && !companies.data ? (
            <TableSkeleton rows={4} cols={6} />
          ) : (
            <div className="table-scroll">
              <table className="table">
                <thead>
                  <tr>
                    <th>Code</th>
                    <th>Company / Payer Name</th>
                    <th>Type</th>
                    <th>Contact Person</th>
                    <th>Phone</th>
                    <th>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {(companies.data || []).length === 0 ? (
                    <tr><td colSpan="6" className="muted text-center pad">No insurance companies or corporate payers added yet.</td></tr>
                  ) : (
                    companies.data.map((co) => (
                      <tr key={co.id}>
                        <td className="mono strong">{co.code}</td>
                        <td><strong>{co.name}</strong></td>
                        <td><Badge value={co.payer_type} /></td>
                        <td>{co.contact_person || '—'}</td>
                        <td>{co.phone || '—'}</td>
                        <td><Badge value={co.is_active ? 'available' : 'inactive'} tone={co.is_active ? 'success' : 'neutral'} /></td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {modal && (
        <Modal
          title={
            modal === 'new_claim'
              ? 'File Insurance / Corporate Claim'
              : modal === 'new_company'
              ? 'Add Insurance / Corporate Payer'
              : modal.kind === 'approve'
              ? `Approve Claim ${modal.claim.claim_number}`
              : modal.kind === 'reject'
              ? `Reject Claim ${modal.claim.claim_number}`
              : `Settle Claim ${modal.claim.claim_number}`
          }
          onClose={() => setModal(null)}
        >
          <form onSubmit={submitForm} className="form-grid">
            {modal === 'new_claim' && (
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
                <label className="field form-wide">
                  <span>Insurance / Corporate Payer <b className="req">*</b></span>
                  <select required value={form.insurance_company || ''} onChange={(e) => setForm({ ...form, insurance_company: e.target.value })}>
                    <option value="">Select payer…</option>
                    {(companies.data || []).map((co) => (
                      <option key={co.id} value={co.id}>{co.name} ({co.code})</option>
                    ))}
                  </select>
                </label>
                <label className="field">
                  <span>Policy / Employee ID <b className="req">*</b></span>
                  <input required value={form.policy_number || ''} onChange={(e) => setForm({ ...form, policy_number: e.target.value })} />
                </label>
                <label className="field">
                  <span>Claim Amount (₹) <b className="req">*</b></span>
                  <input type="number" step="0.01" min="1" required value={form.claim_amount || ''} onChange={(e) => setForm({ ...form, claim_amount: e.target.value })} />
                </label>
                <label className="field form-wide">
                  <span>Submitted Documents Reference</span>
                  <input value={form.documents_reference || ''} onChange={(e) => setForm({ ...form, documents_reference: e.target.value })} placeholder="e.g. Pre-auth ID, Discharge summary, KYC" />
                </label>
              </>
            )}

            {modal === 'new_company' && (
              <>
                <label className="field">
                  <span>Code <b className="req">*</b></span>
                  <input required value={form.code || ''} onChange={(e) => setForm({ ...form, code: e.target.value.toUpperCase() })} placeholder="e.g. STAR-HLT" />
                </label>
                <label className="field">
                  <span>Payer Type</span>
                  <select value={form.payer_type || 'insurance'} onChange={(e) => setForm({ ...form, payer_type: e.target.value })}>
                    <option value="insurance">Health Insurance</option>
                    <option value="tpa">TPA</option>
                    <option value="corporate">Corporate / Employer</option>
                  </select>
                </label>
                <label className="field form-wide">
                  <span>Company Name <b className="req">*</b></span>
                  <input required value={form.name || ''} onChange={(e) => setForm({ ...form, name: e.target.value })} placeholder="e.g. Star Health & Allied Insurance" />
                </label>
                <label className="field">
                  <span>Contact Person</span>
                  <input value={form.contact_person || ''} onChange={(e) => setForm({ ...form, contact_person: e.target.value })} />
                </label>
                <label className="field">
                  <span>Phone</span>
                  <input value={form.phone || ''} onChange={(e) => setForm({ ...form, phone: e.target.value })} />
                </label>
              </>
            )}

            {modal?.kind === 'approve' && (
              <>
                <label className="field">
                  <span>Approved Amount (₹) <b className="req">*</b></span>
                  <input type="number" step="0.01" min="0.01" max={modal.claim.claim_amount} required value={form.approved_amount || ''} onChange={(e) => setForm({ ...form, approved_amount: e.target.value })} />
                </label>
                <label className="field form-wide">
                  <span>Approval Remarks</span>
                  <input value={form.remarks || ''} onChange={(e) => setForm({ ...form, remarks: e.target.value })} />
                </label>
              </>
            )}

            {modal?.kind === 'reject' && (
              <label className="field form-wide">
                <span>Rejection Reason <b className="req">*</b></span>
                <input required value={form.remarks || ''} onChange={(e) => setForm({ ...form, remarks: e.target.value })} placeholder="Reason documented by payer / TPA" />
              </label>
            )}

            {modal?.kind === 'settle' && (
              <>
                <label className="field">
                  <span>Settled Amount (₹) <b className="req">*</b></span>
                  <input type="number" step="0.01" min="0.01" max={modal.claim.approved_amount} required value={form.settled_amount || ''} onChange={(e) => setForm({ ...form, settled_amount: e.target.value })} />
                </label>
                <label className="field">
                  <span>UTR / Settlement Reference</span>
                  <input value={form.reference || ''} onChange={(e) => setForm({ ...form, reference: e.target.value })} />
                </label>
              </>
            )}

            <div className="form-actions form-wide">
              <button type="button" className="btn" onClick={() => setModal(null)}>Cancel</button>
              <button type="submit" className="btn btn-primary" disabled={busy}>
                {busy ? 'Saving…' : 'Confirm'}
              </button>
            </div>
          </form>
        </Modal>
      )}
    </>
  );
}
