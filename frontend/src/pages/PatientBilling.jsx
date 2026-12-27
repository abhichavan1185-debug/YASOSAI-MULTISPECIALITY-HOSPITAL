import { useEffect, useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import {
  BedDouble,
  CreditCard,
  Download,
  FilePlus2,
  IndianRupee,
  Receipt,
  RefreshCw,
  RotateCcw,
  ShieldCheck,
  UserRound,
  Wallet,
} from 'lucide-react';
import api, { errorMessage, openProtectedPdf } from '../services/api.js';
import { useAuth } from '../context/AuthContext.jsx';
import { useToast } from '../context/ToastContext.jsx';
import ReferenceField from '../components/ReferenceField.jsx';
import {
  Alert,
  Badge,
  EmptyState,
  Loading,
  Modal,
  PageHeader,
  StatCard,
  Tabs,
} from '../components/ui.jsx';
import { fmtDate, fmtDateTime, money, titleCase } from '../utils/format.js';

const INVOICE_TYPES = [
  ['opd', 'OPD Consultation Invoice'],
  ['ipd', 'IPD Admission Invoice'],
  ['emergency', 'Emergency Invoice'],
  ['pharmacy', 'Pharmacy Invoice'],
  ['laboratory', 'Laboratory Invoice'],
  ['radiology', 'Radiology Invoice'],
  ['surgery', 'Surgery / OT Invoice'],
  ['icu', 'ICU Invoice'],
  ['nursing', 'Nursing Charges Invoice'],
  ['bed', 'Bed Charges Invoice'],
  ['procedure', 'Procedure Charges Invoice'],
  ['miscellaneous', 'Miscellaneous Invoice'],
];

export default function PatientBilling() {
  const [params, setParams] = useSearchParams();
  const navigate = useNavigate();
  const { hasRole } = useAuth();
  const toast = useToast();
  const canWrite = hasRole('hospital_admin', 'billing_executive', 'accountant', 'receptionist');

  const [patientId, setPatientId] = useState(params.get('patient') || '');
  const [patientLabel, setPatientLabel] = useState('');
  const [summary, setSummary] = useState(null);
  const [loading, setLoading] = useState(false);
  const [tab, setTab] = useState('invoices');
  const [modal, setModal] = useState(null); // 'invoice' | 'advance' | 'refund'
  const [form, setForm] = useState({});
  const [msg, setMsg] = useState(null);
  const [busy, setBusy] = useState(false);

  const loadSummary = async (pid) => {
    if (!pid) {
      setSummary(null);
      return;
    }
    setLoading(true);
    setMsg(null);
    try {
      const { data } = await api.get(`/billing/patient-summary/${pid}/`);
      setSummary(data);
      setPatientLabel(`${data.patient.full_name} (${data.patient.patient_id})`);
    } catch (e) {
      setSummary(null);
      setMsg({ tone: 'danger', text: errorMessage(e) });
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (patientId) loadSummary(patientId);
  }, [patientId]);

  const selectPatient = (id, label) => {
    setPatientId(id || '');
    setPatientLabel(label || '');
    if (id) setParams({ patient: id });
    else setParams({});
  };

  const generateIpdBill = async (admissionId) => {
    setBusy(true);
    try {
      const { data } = await api.post('/billing/invoices/generate-ipd/', { admission: admissionId });
      toast.success(`IPD invoice ${data.invoice_number} updated from bed stay & orders.`);
      navigate(`/invoices/${data.id}`);
    } catch (e) {
      setMsg({ tone: 'danger', text: errorMessage(e) });
    } finally {
      setBusy(false);
    }
  };

  const submitModal = async (e) => {
    e.preventDefault();
    setBusy(true);
    setMsg(null);
    try {
      if (modal === 'invoice') {
        const payload = {
          patient: patientId,
          invoice_type: form.invoice_type || 'opd',
          admission: form.admission || undefined,
          appointment: form.appointment || undefined,
          is_inter_state: !!form.is_inter_state,
          place_of_supply: form.is_inter_state ? 'Other State (IGST)' : 'Maharashtra (27)',
          notes: form.notes || '',
        };
        const { data } = await api.post('/billing/invoices/', payload);
        toast.success(`Invoice ${data.invoice_number} created.`);
        setModal(null);
        navigate(`/invoices/${data.id}`);
        return;
      }
      if (modal === 'advance') {
        await api.post('/billing/payments/', {
          patient: patientId,
          payment_type: 'advance',
          method: form.method || 'cash',
          amount: form.amount,
          reference: form.reference || '',
          bank_name: form.bank_name || '',
          idempotency_key: form.idempotency_key,
          notes: form.notes || 'Patient advance deposit',
        });
        toast.success('Advance deposit recorded.');
      }
      if (modal === 'refund') {
        await api.post('/billing/refund-requests/', {
          patient: patientId,
          invoice: form.invoice,
          amount: form.amount,
          method: form.method || 'bank_transfer',
          reason: form.reason,
        });
        toast.success('Refund request submitted for finance approval.');
      }
      setModal(null);
      setForm({});
      await loadSummary(patientId);
    } catch (e2) {
      setMsg({ tone: 'danger', text: errorMessage(e2) });
    } finally {
      setBusy(false);
    }
  };

  return (
    <>
      <PageHeader
        title="Patient Billing Console"
        subtitle="Search patients by ID, name, or mobile number to manage bills, deposits, refunds, and claims"
      >
        <button type="button" className="btn" onClick={() => navigate('/billing-dashboard')}>
          Billing Overview
        </button>
      </PageHeader>

      <div className="card">
        <label className="field">
          <span>Search & Select Patient</span>
          <ReferenceField
            related="patients/patients"
            value={patientId}
            initialLabel={patientLabel}
            onChange={selectPatient}
            placeholder="Type patient name, YH ID, or 10-digit mobile number…"
          />
        </label>
      </div>

      {msg && <Alert tone={msg.tone}>{msg.text}</Alert>}

      {!patientId && (
        <div className="card">
          <EmptyState
            icon={UserRound}
            title="Select a patient to view billing profile"
            hint="Search by patient name, patient ID (e.g. YH2026000001), or phone number above."
          />
        </div>
      )}

      {loading && <Loading label="Loading patient billing account…" />}

      {summary && !loading && (
        <>
          <div className="patient-hero">
            <div className="patient-hero-main">
              <div className="patient-avatar">{summary.patient.full_name.slice(0, 2).toUpperCase()}</div>
              <div>
                <h2 style={{ margin: 0, fontSize: '1.2rem' }}>{summary.patient.full_name}</h2>
                <div className="patient-chips">
                  <span className="meta-chip mono">{summary.patient.patient_id}</span>
                  <span className="meta-chip">{summary.patient.age} yrs · {titleCase(summary.patient.gender)}</span>
                  <span className="meta-chip">{summary.patient.phone}</span>
                </div>
              </div>
            </div>
            {canWrite && (
              <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap' }}>
                <button
                  type="button"
                  className="btn btn-primary btn-sm"
                  onClick={() => {
                    setForm({ invoice_type: 'opd', is_inter_state: false });
                    setModal('invoice');
                  }}
                >
                  <FilePlus2 size={14} /> New Invoice
                </button>
                <button
                  type="button"
                  className="btn btn-secondary btn-sm"
                  onClick={() => {
                    setForm({ method: 'cash', idempotency_key: `ADV-${Date.now()}-${Math.random().toString(36).slice(2, 8)}` });
                    setModal('advance');
                  }}
                >
                  <Wallet size={14} /> Collect Advance
                </button>
                <button
                  type="button"
                  className="btn btn-sm"
                  onClick={() => {
                    const paidInv = summary.invoices.find((i) => Number(i.amount_paid) > 0);
                    setForm({ invoice: paidInv?.id || '', method: 'bank_transfer' });
                    setModal('refund');
                  }}
                >
                  <RotateCcw size={14} /> Request Refund
                </button>
                <button type="button" className="btn btn-sm" onClick={() => loadSummary(patientId)}>
                  <RefreshCw size={14} />
                </button>
              </div>
            )}
          </div>

          <div className="stat-grid">
            <StatCard label="Total Billed" value={money(summary.totals.total_billed)} icon={Receipt} />
            <StatCard label="Total Paid" value={money(summary.totals.total_paid)} tone="success" icon={CreditCard} />
            <StatCard
              label="Outstanding Due"
              value={money(summary.totals.total_outstanding)}
              tone={Number(summary.totals.total_outstanding) > 0 ? 'danger' : 'success'}
              icon={IndianRupee}
            />
            <StatCard label="Advance Balance" value={money(summary.totals.advance_balance)} tone="info" icon={Wallet} />
          </div>

          {summary.active_admissions.length > 0 && (
            <div className="card card-subtle card-accent">
              <div className="widget-head" style={{ marginBottom: '0.4rem' }}>
                <h3 style={{ display: 'flex', alignItems: 'center', gap: '0.45rem' }}>
                  <BedDouble size={17} color="var(--secondary)" /> Active IPD Admission Linked
                </h3>
              </div>
              {summary.active_admissions.map((a) => (
                <div key={a.id} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.6rem' }}>
                  <div>
                    <strong className="mono">{a.admission_no}</strong> · {a.bed} · {a.doctor} · Admitted {fmtDateTime(a.admitted_at)}
                  </div>
                  {canWrite && (
                    <button type="button" className="btn btn-sm btn-secondary" disabled={busy} onClick={() => generateIpdBill(a.id)}>
                      Sync & Open IPD Bill
                    </button>
                  )}
                </div>
              ))}
            </div>
          )}

          <Tabs
            active={tab}
            onChange={setTab}
            items={[
              { key: 'invoices', label: 'Invoices', icon: Receipt, count: summary.invoices.length },
              { key: 'payments', label: 'Payments & Receipts', icon: CreditCard, count: summary.payments.length },
              { key: 'claims', label: 'Insurance Claims', icon: ShieldCheck, count: summary.insurance_claims.length },
              { key: 'refunds', label: 'Refund Requests', icon: RotateCcw, count: summary.refund_requests.length },
            ]}
          />

          {tab === 'invoices' && (
            <div className="card table-card">
              <div className="table-scroll">
                <table className="table">
                  <thead>
                    <tr>
                      <th>Invoice #</th>
                      <th>Category</th>
                      <th>Date</th>
                      <th>Status</th>
                      <th>Total</th>
                      <th>Paid</th>
                      <th>Balance Due</th>
                      <th className="actions-col">Actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {summary.invoices.length === 0 ? (
                      <tr><td colSpan="8" className="muted text-center pad">No invoices for this patient yet.</td></tr>
                    ) : (
                      summary.invoices.map((inv) => (
                        <tr key={inv.id}>
                          <td className="mono strong">{inv.invoice_number}</td>
                          <td>{inv.invoice_type_label}</td>
                          <td className="muted">{fmtDate(inv.invoice_date)}</td>
                          <td><Badge value={inv.status} /></td>
                          <td className="tabular">{money(inv.total_amount)}</td>
                          <td className="tabular" style={{ color: 'var(--success)' }}>{money(inv.amount_paid)}</td>
                          <td className="tabular strong" style={{ color: Number(inv.balance_due) > 0 ? 'var(--danger)' : 'var(--success)' }}>
                            {money(inv.balance_due)}
                          </td>
                          <td className="actions-col">
                            <button type="button" className="btn btn-sm" onClick={() => navigate(`/invoices/${inv.id}`)}>Open</button>
                            <button type="button" className="btn btn-sm" onClick={() => openProtectedPdf(`/billing/invoices/${inv.id}/pdf/`)}>PDF</button>
                          </td>
                        </tr>
                      ))
                    )}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {tab === 'payments' && (
            <div className="card table-card">
              <div className="table-scroll">
                <table className="table">
                  <thead>
                    <tr>
                      <th>Receipt #</th>
                      <th>Type</th>
                      <th>Method</th>
                      <th>Invoice</th>
                      <th>Verification</th>
                      <th>Amount</th>
                      <th>Paid At</th>
                      <th className="actions-col">Receipt</th>
                    </tr>
                  </thead>
                  <tbody>
                    {summary.payments.length === 0 ? (
                      <tr><td colSpan="8" className="muted text-center pad">No payments or deposits recorded.</td></tr>
                    ) : (
                      summary.payments.map((p) => (
                        <tr key={p.id}>
                          <td className="mono strong">{p.receipt_number}</td>
                          <td><Badge value={p.payment_type} /></td>
                          <td>{p.method}</td>
                          <td className="mono">{p.invoice_number}</td>
                          <td><Badge value={p.verification_status} tone={p.verification_status === 'verified' ? 'success' : 'warning'} /></td>
                          <td className="tabular strong">{money(p.amount)}</td>
                          <td className="muted">{fmtDateTime(p.paid_at)}</td>
                          <td className="actions-col">
                            <button type="button" className="link small" onClick={() => openProtectedPdf(`/billing/payments/${p.id}/receipt/`)}>
                              <Download size={14} /> PDF
                            </button>
                          </td>
                        </tr>
                      ))
                    )}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {tab === 'claims' && (
            <div className="card table-card">
              <div className="table-scroll">
                <table className="table">
                  <thead>
                    <tr>
                      <th>Claim #</th>
                      <th>Company</th>
                      <th>Policy #</th>
                      <th>Claimed</th>
                      <th>Approved</th>
                      <th>Settled</th>
                      <th>Status</th>
                    </tr>
                  </thead>
                  <tbody>
                    {summary.insurance_claims.length === 0 ? (
                      <tr><td colSpan="7" className="muted text-center pad">No insurance claims filed.</td></tr>
                    ) : (
                      summary.insurance_claims.map((c) => (
                        <tr key={c.id}>
                          <td className="mono strong">{c.claim_number}</td>
                          <td>{c.insurance_company_label || `#${c.insurance_company}`}</td>
                          <td className="mono">{c.policy_number}</td>
                          <td className="tabular">{money(c.claim_amount)}</td>
                          <td className="tabular">{money(c.approved_amount)}</td>
                          <td className="tabular">{money(c.settled_amount)}</td>
                          <td><Badge value={c.status} /></td>
                        </tr>
                      ))
                    )}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {tab === 'refunds' && (
            <div className="card table-card">
              <div className="table-scroll">
                <table className="table">
                  <thead>
                    <tr>
                      <th>Refund #</th>
                      <th>Invoice</th>
                      <th>Method</th>
                      <th>Amount</th>
                      <th>Reason</th>
                      <th>Status</th>
                    </tr>
                  </thead>
                  <tbody>
                    {summary.refund_requests.length === 0 ? (
                      <tr><td colSpan="6" className="muted text-center pad">No refund requests found.</td></tr>
                    ) : (
                      summary.refund_requests.map((r) => (
                        <tr key={r.id}>
                          <td className="mono strong">{r.refund_number}</td>
                          <td>{r.invoice_label || `#${r.invoice}`}</td>
                          <td>{titleCase(r.method)}</td>
                          <td className="tabular strong">{money(r.amount)}</td>
                          <td>{r.reason}</td>
                          <td><Badge value={r.status} /></td>
                        </tr>
                      ))
                    )}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </>
      )}

      {modal && (
        <Modal
          title={
            modal === 'invoice'
              ? 'Create Patient Invoice'
              : modal === 'advance'
              ? 'Collect Advance Deposit'
              : 'Submit Refund Request'
          }
          onClose={() => setModal(null)}
        >
          <form onSubmit={submitModal} className="form-grid">
            {modal === 'invoice' && (
              <>
                <label className="field">
                  <span>Invoice Type <b className="req">*</b></span>
                  <select value={form.invoice_type || 'opd'} onChange={(e) => setForm({ ...form, invoice_type: e.target.value })}>
                    {INVOICE_TYPES.map(([k, v]) => (
                      <option key={k} value={k}>{v}</option>
                    ))}
                  </select>
                </label>
                <label className="field">
                  <span>Place of Supply</span>
                  <select
                    value={form.is_inter_state ? 'inter' : 'intra'}
                    onChange={(e) => setForm({ ...form, is_inter_state: e.target.value === 'inter' })}
                  >
                    <option value="intra">Intra-State (CGST + SGST)</option>
                    <option value="inter">Inter-State (IGST)</option>
                  </select>
                </label>
                {summary?.active_admissions?.length > 0 && (
                  <label className="field form-wide">
                    <span>Link Active Admission (optional)</span>
                    <select value={form.admission || ''} onChange={(e) => setForm({ ...form, admission: e.target.value })}>
                      <option value="">None</option>
                      {summary.active_admissions.map((a) => (
                        <option key={a.id} value={a.id}>{a.admission_no} — {a.bed}</option>
                      ))}
                    </select>
                  </label>
                )}
                {summary?.recent_appointments?.length > 0 && (
                  <label className="field form-wide">
                    <span>Link Appointment (optional)</span>
                    <select value={form.appointment || ''} onChange={(e) => setForm({ ...form, appointment: e.target.value })}>
                      <option value="">None</option>
                      {summary.recent_appointments.map((ap) => (
                        <option key={ap.id} value={ap.id}>{ap.date} · {ap.doctor} ({ap.department})</option>
                      ))}
                    </select>
                  </label>
                )}
                <label className="field form-wide">
                  <span>Notes</span>
                  <input value={form.notes || ''} onChange={(e) => setForm({ ...form, notes: e.target.value })} placeholder="Billing notes…" />
                </label>
              </>
            )}

            {modal === 'advance' && (
              <>
                <label className="field">
                  <span>Method <b className="req">*</b></span>
                  <select value={form.method || 'cash'} onChange={(e) => setForm({ ...form, method: e.target.value })}>
                    <option value="cash">Cash</option>
                    <option value="upi">UPI / QR Code</option>
                    <option value="card">Debit / Credit Card</option>
                    <option value="bank_transfer">Bank Transfer (NEFT/RTGS)</option>
                    <option value="cheque">Cheque / DD</option>
                  </select>
                </label>
                <label className="field">
                  <span>Deposit Amount (₹) <b className="req">*</b></span>
                  <input type="number" step="0.01" min="1" required value={form.amount || ''} onChange={(e) => setForm({ ...form, amount: e.target.value })} />
                </label>
                <label className="field form-wide">
                  <span>Transaction Reference</span>
                  <input value={form.reference || ''} onChange={(e) => setForm({ ...form, reference: e.target.value })} placeholder="UTR / Card ref / Receipt ref" />
                </label>
              </>
            )}

            {modal === 'refund' && (
              <>
                <label className="field form-wide">
                  <span>Paid Invoice <b className="req">*</b></span>
                  <select required value={form.invoice || ''} onChange={(e) => setForm({ ...form, invoice: e.target.value })}>
                    <option value="">Select paid invoice…</option>
                    {(summary?.invoices || [])
                      .filter((i) => Number(i.amount_paid) > 0)
                      .map((i) => (
                        <option key={i.id} value={i.id}>{i.invoice_number} — Paid {money(i.amount_paid)}</option>
                      ))}
                  </select>
                </label>
                <label className="field">
                  <span>Refund Amount (₹) <b className="req">*</b></span>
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
                  <span>Reason for Refund <b className="req">*</b></span>
                  <input required value={form.reason || ''} onChange={(e) => setForm({ ...form, reason: e.target.value })} placeholder="e.g. Duplicate payment / cancelled procedure" />
                </label>
              </>
            )}

            <div className="form-actions form-wide">
              <button type="button" className="btn" onClick={() => setModal(null)}>Cancel</button>
              <button type="submit" className="btn btn-primary" disabled={busy}>
                {busy ? 'Processing…' : 'Confirm'}
              </button>
            </div>
          </form>
        </Modal>
      )}
    </>
  );
}
