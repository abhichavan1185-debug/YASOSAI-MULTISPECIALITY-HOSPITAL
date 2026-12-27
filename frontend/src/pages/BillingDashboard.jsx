import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import {
  ArrowRight,
  BarChart3,
  Building2,
  CreditCard,
  Download,
  FilePlus2,
  IndianRupee,
  Receipt,
  RotateCcw,
  Settings,
  ShieldCheck,
  UserRound,
} from 'lucide-react';
import api, { errorMessage, openProtectedPdf } from '../services/api.js';
import useAsync from '../hooks/useAsync.js';
import { useAuth } from '../context/AuthContext.jsx';
import { useToast } from '../context/ToastContext.jsx';
import { Alert, Badge, ErrorState, Modal, PageHeader, StatCard, StatSkeleton, TableSkeleton } from '../components/ui.jsx';
import ReferenceField from '../components/ReferenceField.jsx';
import { money } from '../utils/format.js';

const iso = (d) => d.toISOString().slice(0, 10);

const INVOICE_CATEGORIES = [
  ['opd', 'OPD Consultation Invoice'],
  ['ipd', 'IPD Admission Invoice'],
  ['pharmacy', 'Pharmacy Invoice'],
  ['laboratory', 'Laboratory Invoice'],
  ['radiology', 'Radiology Invoice'],
  ['surgery', 'Surgery Invoice'],
  ['icu', 'ICU Invoice'],
  ['nursing', 'Nursing Charges Invoice'],
  ['emergency', 'Emergency Invoice'],
  ['bed', 'Bed Charges Invoice'],
  ['doctor_consultation', 'Doctor Consultation Invoice'],
  ['procedure', 'Procedure Charges Invoice'],
  ['discharge', 'Discharge Final Bill'],
  ['miscellaneous', 'Miscellaneous Hospital Invoice'],
];

const CHART_TOOLTIP_STYLE = {
  backgroundColor: 'var(--surface)',
  border: '1px solid var(--border)',
  borderRadius: '10px',
  color: 'var(--text)',
  boxShadow: 'var(--shadow-md)',
  fontSize: '0.82rem',
};

export default function BillingDashboard() {
  const navigate = useNavigate();
  const { hasRole } = useAuth();
  const toast = useToast();
  const isAdmin = hasRole('hospital_admin', 'super_admin');
  const isBillingStaff = hasRole('hospital_admin', 'billing_executive', 'accountant', 'receptionist');

  const now = new Date();
  const monthStart = new Date(now.getFullYear(), now.getMonth(), 1);
  const [range, setRange] = useState({ from: iso(monthStart), to: iso(now) });

  const { data, loading, error, reload } = useAsync(
    () => api.get('/billing/dashboard/', { params: range }).then((r) => r.data),
    [range.from, range.to]
  );

  const [modal, setModal] = useState(null);
  const [invForm, setInvForm] = useState({
    patient: '',
    patientLabel: '',
    invoice_type: 'opd',
    is_inter_state: false,
    place_of_supply: 'Maharashtra (27)',
    notes: '',
  });
  const [settingsForm, setSettingsForm] = useState(null);
  const [msg, setMsg] = useState(null);
  const [busy, setBusy] = useState(false);

  const openSettings = async () => {
    try {
      const res = await api.get('/billing/hospital-settings/');
      setSettingsForm(res.data);
      setModal('hospital_settings');
    } catch (e) {
      setMsg({ tone: 'danger', text: errorMessage(e) });
    }
  };

  const saveSettings = async (e) => {
    e.preventDefault();
    setBusy(true);
    setMsg(null);
    try {
      await api.put('/billing/hospital-settings/', settingsForm);
      const ok = 'Hospital settings updated. Changes apply to all new invoices and PDFs.';
      setMsg({ tone: 'success', text: ok });
      toast.success(ok);
      setModal(null);
      reload();
    } catch (e) {
      setMsg({ tone: 'danger', text: errorMessage(e) });
    } finally {
      setBusy(false);
    }
  };

  const createInvoice = async (e) => {
    e.preventDefault();
    if (!invForm.patient) {
      setMsg({ tone: 'danger', text: 'Please select a registered patient.' });
      return;
    }
    setBusy(true);
    setMsg(null);
    try {
      const res = await api.post('/billing/invoices/', {
        patient: invForm.patient,
        invoice_type: invForm.invoice_type,
        is_inter_state: invForm.is_inter_state,
        place_of_supply: invForm.is_inter_state ? 'Other State (IGST)' : 'Maharashtra (27)',
        notes: invForm.notes,
      });
      toast.success('Invoice created.');
      setModal(null);
      navigate(`/invoices/${res.data.id}`);
    } catch (e) {
      setMsg({ tone: 'danger', text: errorMessage(e) });
    } finally {
      setBusy(false);
    }
  };

  return (
    <>
      <PageHeader
        title="Billing & Revenue Management"
        subtitle="Real-time verified collections, billed revenue, GST compliance, and claims"
      >
        {isBillingStaff && (
          <button type="button" className="btn btn-primary" onClick={() => setModal('create_invoice')}>
            <FilePlus2 size={16} /> Create Invoice
          </button>
        )}
        <button type="button" className="btn" onClick={() => navigate('/billing/patient')}>
          <UserRound size={15} /> Patient Billing
        </button>
        <button type="button" className="btn" onClick={() => navigate('/billing/insurance')}>
          <ShieldCheck size={15} /> Insurance
        </button>
        <button type="button" className="btn" onClick={() => navigate('/billing/refunds')}>
          <RotateCcw size={15} /> Refunds
        </button>
        <button type="button" className="btn" onClick={() => navigate('/billing/reports')}>
          <BarChart3 size={15} /> Reports
        </button>
        {isAdmin && (
          <button type="button" className="btn" onClick={openSettings}>
            <Settings size={15} /> Settings
          </button>
        )}
      </PageHeader>

      {msg && <Alert tone={msg.tone}>{msg.text}</Alert>}

      <div className="card card-subtle" style={{ padding: '0.85rem 1.15rem' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.8rem' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem', flexWrap: 'wrap' }}>
            <Building2 size={17} color="var(--secondary)" />
            <strong>YASOSAI MULTISPECIALITY HOSPITAL</strong>
            <span className="badge badge-success">GST Ready · Verified Collections Only</span>
          </div>
          <div style={{ display: 'flex', gap: '0.5rem', alignItems: 'center', flexWrap: 'wrap' }}>
            <span className="muted small">Period:</span>
            <input type="date" value={range.from} max={range.to} onChange={(e) => setRange({ ...range, from: e.target.value })} aria-label="From date" />
            <input type="date" value={range.to} min={range.from} onChange={(e) => setRange({ ...range, to: e.target.value })} aria-label="To date" />
          </div>
        </div>
      </div>

      {loading && !data ? (
        <>
          <StatSkeleton count={6} />
          <div className="grid-2">
            <div className="card"><TableSkeleton rows={5} cols={5} /></div>
            <div className="card"><TableSkeleton rows={5} cols={5} /></div>
          </div>
        </>
      ) : error ? (
        <ErrorState message={error} onRetry={reload} />
      ) : (
        <>
          <div className="stat-grid">
            {data.cards.map((c) => (
              <StatCard key={c.key} label={c.label} value={c.value} tone={c.tone} icon={IndianRupee} />
            ))}
          </div>

          {/* Invoice & Claim Status Summary Strip */}
          <div className="grid-2">
            <div className="card">
              <div className="widget-head">
                <h3>Invoice Status Summary</h3>
                <Link to="/r/billing/invoices" className="link small">All invoices <ArrowRight size={13} /></Link>
              </div>
              <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap' }}>
                <span className="badge badge-success">Paid: {data.metrics?.paid_invoices_count || 0}</span>
                <span className="badge badge-warning">Partially Paid: {data.metrics?.partially_paid_count || 0}</span>
                <span className="badge badge-danger">Open / Pending: {data.metrics?.pending_invoices_count || 0}</span>
                <span className="badge badge-neutral">Draft: {data.status_dist?.draft || 0}</span>
                <span className="badge badge-info">Refunded: {data.status_dist?.refunded || 0}</span>
              </div>
              {data.payment_methods?.length > 0 && (
                <div style={{ marginTop: '0.9rem', display: 'grid', gap: '0.35rem' }}>
                  <span className="small muted strong">Verified Collections by Payment Method (Selected Period)</span>
                  {data.payment_methods.map((pm) => (
                    <div key={pm.method} style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.84rem' }}>
                      <span>{pm.label} <small className="muted">({pm.count})</small></span>
                      <strong className="tabular">{money(pm.total)}</strong>
                    </div>
                  ))}
                </div>
              )}
            </div>

            <div className="card">
              <div className="widget-head">
                <h3>Insurance Claims & Refund Queue</h3>
                <Link to="/billing/insurance" className="link small">Manage claims <ArrowRight size={13} /></Link>
              </div>
              <dl className="summary">
                <dt>Total Claims</dt>
                <dd>{data.claims_summary?.total || 0}</dd>
                <dt>Pending / Under Review</dt>
                <dd><span className="badge badge-warning">{data.claims_summary?.pending || 0}</span></dd>
                <dt>Approved Claims Amount</dt>
                <dd>{money(data.claims_summary?.approved_amount || 0)}</dd>
                <dt>Settled Insurance Amount</dt>
                <dd style={{ color: 'var(--success)', fontWeight: 700 }}>{money(data.claims_summary?.settled_amount || 0)}</dd>
                <dt>Pending Refund Approvals</dt>
                <dd>
                  <Link to="/billing/refunds" className="badge badge-info">
                    {data.metrics?.pending_refund_requests || 0} awaiting review
                  </Link>
                </dd>
              </dl>
            </div>
          </div>

          <div className="grid-2">
            <div className="card">
              <div className="widget-head">
                <h3>Daily Billed vs Verified Collected (7 Days)</h3>
                <span className="badge badge-neutral">INR (₹)</span>
              </div>
              <ResponsiveContainer width="100%" height={235}>
                <BarChart data={data.trend}>
                  <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
                  <XAxis dataKey="date" tick={{ fill: 'var(--muted)', fontSize: 12 }} />
                  <YAxis tick={{ fill: 'var(--muted)', fontSize: 12 }} />
                  <Tooltip contentStyle={CHART_TOOLTIP_STYLE} formatter={(value) => [`₹${value.toLocaleString()}`, '']} />
                  <Legend />
                  <Bar dataKey="billing" name="Billed (₹)" fill="var(--secondary)" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="collection" name="Collected (₹)" fill="var(--accent)" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>

            <div className="card">
              <div className="widget-head">
                <h3>Collected Revenue by Category</h3>
                <span className="badge badge-neutral">Net Paid</span>
              </div>
              <ResponsiveContainer width="100%" height={235}>
                <BarChart data={data.category_revenue} layout="vertical" margin={{ left: 24 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
                  <XAxis type="number" tick={{ fill: 'var(--muted)', fontSize: 12 }} />
                  <YAxis type="category" dataKey="category" width={140} tick={{ fill: 'var(--muted)', fontSize: 12 }} />
                  <Tooltip contentStyle={CHART_TOOLTIP_STYLE} formatter={(value) => [`₹${value.toLocaleString()}`, 'Revenue']} />
                  <Bar dataKey="revenue" fill="var(--secondary)" radius={[0, 4, 4, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="grid-2">
            <div className="card table-card">
              <div className="widget-head pad">
                <h3>Outstanding Invoices</h3>
                <Link to="/r/billing/invoices" className="link small">View all <ArrowRight size={13} /></Link>
              </div>
              <div className="table-scroll">
                <table className="table compact">
                  <thead>
                    <tr>
                      <th>Invoice No</th>
                      <th>Patient</th>
                      <th>Total</th>
                      <th>Balance Due</th>
                      <th className="actions-col">Action</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.pending_invoices.length === 0 ? (
                      <tr><td colSpan="5" className="muted pad text-center">No outstanding invoices. All bills settled!</td></tr>
                    ) : (
                      data.pending_invoices.map((inv) => (
                        <tr key={inv.id}>
                          <td className="mono"><strong>{inv.invoice_number}</strong></td>
                          <td>{inv.patient_name} <small className="muted">({inv.patient_id})</small></td>
                          <td className="tabular">{money(inv.total_amount)}</td>
                          <td className="tabular strong" style={{ color: 'var(--danger)' }}>{money(inv.balance_due)}</td>
                          <td className="actions-col">
                            <button type="button" className="btn btn-sm" onClick={() => navigate(`/invoices/${inv.id}`)}>View / Pay</button>
                          </td>
                        </tr>
                      ))
                    )}
                  </tbody>
                </table>
              </div>
            </div>

            <div className="card table-card">
              <div className="widget-head pad">
                <h3>Recent Verified Transactions</h3>
                <Link to="/r/billing/payments" className="link small">View all <ArrowRight size={13} /></Link>
              </div>
              <div className="table-scroll">
                <table className="table compact">
                  <thead>
                    <tr>
                      <th>Receipt</th>
                      <th>Patient</th>
                      <th>Method</th>
                      <th>Amount</th>
                      <th className="actions-col">Print</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.recent_transactions.length === 0 ? (
                      <tr><td colSpan="5" className="muted pad text-center">No verified payment transactions yet.</td></tr>
                    ) : (
                      data.recent_transactions.map((tx) => (
                        <tr key={tx.id}>
                          <td className="mono"><strong>{tx.receipt_number}</strong></td>
                          <td>{tx.patient_name}</td>
                          <td><Badge value={tx.method} /></td>
                          <td className="tabular strong" style={{ color: 'var(--success)' }}>{money(tx.amount)}</td>
                          <td className="actions-col">
                            <button type="button" className="link small" onClick={() => openProtectedPdf(`/billing/payments/${tx.id}/receipt/`)}>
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
          </div>
        </>
      )}

      {modal === 'create_invoice' && (
        <Modal title="Generate New Hospital Invoice" onClose={() => setModal(null)}>
          <form onSubmit={createInvoice} className="form-grid">
            <div className="field form-wide">
              <label>
                <span>Select Patient <b className="req">*</b></span>
                <ReferenceField
                  related="patients/patients"
                  value={invForm.patient}
                  initialLabel={invForm.patientLabel}
                  onChange={(id, label) => setInvForm((f) => ({ ...f, patient: id, patientLabel: label }))}
                  placeholder="Search patient by name, phone or ID…"
                />
              </label>
            </div>
            <label className="field">
              <span>Invoice Category <b className="req">*</b></span>
              <select value={invForm.invoice_type} onChange={(e) => setInvForm({ ...invForm, invoice_type: e.target.value })}>
                {INVOICE_CATEGORIES.map(([val, label]) => (
                  <option key={val} value={val}>{label}</option>
                ))}
              </select>
            </label>
            <label className="field">
              <span>Place of Supply</span>
              <select value={invForm.is_inter_state ? 'inter' : 'intra'} onChange={(e) => setInvForm({ ...invForm, is_inter_state: e.target.value === 'inter' })}>
                <option value="intra">Intra-State: Maharashtra (CGST + SGST)</option>
                <option value="inter">Inter-State: Outside Maharashtra (IGST)</option>
              </select>
            </label>
            <label className="field form-wide">
              <span>Billing Notes</span>
              <input placeholder="Optional notes…" value={invForm.notes} onChange={(e) => setInvForm({ ...invForm, notes: e.target.value })} />
            </label>
            <div className="form-actions form-wide">
              <button type="button" className="btn" onClick={() => setModal(null)}>Cancel</button>
              <button type="submit" className="btn btn-primary" disabled={busy}>
                {busy ? 'Creating…' : 'Create Invoice & Add Charges'}
              </button>
            </div>
          </form>
        </Modal>
      )}

      {modal === 'hospital_settings' && settingsForm && (
        <Modal title="Hospital Profile & Billing Configuration" onClose={() => setModal(null)} wide>
          <form onSubmit={saveSettings} className="form-grid">
            <label className="field form-wide">
              <span>Hospital Name <b className="req">*</b></span>
              <input required value={settingsForm.name || ''} onChange={(e) => setSettingsForm({ ...settingsForm, name: e.target.value })} />
            </label>
            <label className="field form-wide">
              <span>Bed / Room Billing Rule</span>
              <select value={settingsForm.bed_billing_rule || 'ceil_24h'} onChange={(e) => setSettingsForm({ ...settingsForm, bed_billing_rule: e.target.value })}>
                <option value="ceil_24h">24-hour cycle (minimum 1 day, partial day rounded up)</option>
                <option value="calendar_days">Calendar days (inclusive of admission and release dates)</option>
              </select>
            </label>
            <label className="field">
              <span>Location <b className="req">*</b></span>
              <input required value={settingsForm.location || ''} onChange={(e) => setSettingsForm({ ...settingsForm, location: e.target.value })} />
            </label>
            <label className="field">
              <span>GSTIN</span>
              <input value={settingsForm.gstin || ''} onChange={(e) => setSettingsForm({ ...settingsForm, gstin: e.target.value.toUpperCase() })} />
            </label>
            <label className="field">
              <span>Contact Phone <b className="req">*</b></span>
              <input required value={settingsForm.contact_number || ''} onChange={(e) => setSettingsForm({ ...settingsForm, contact_number: e.target.value })} />
            </label>
            <label className="field">
              <span>Official Email</span>
              <input type="email" value={settingsForm.email || ''} onChange={(e) => setSettingsForm({ ...settingsForm, email: e.target.value })} />
            </label>
            <label className="field form-wide">
              <span>Address <b className="req">*</b></span>
              <textarea rows={2} required value={settingsForm.address || ''} onChange={(e) => setSettingsForm({ ...settingsForm, address: e.target.value })} />
            </label>
            <label className="field form-wide">
              <span>Terms & Conditions</span>
              <textarea rows={3} value={settingsForm.terms_and_conditions || ''} onChange={(e) => setSettingsForm({ ...settingsForm, terms_and_conditions: e.target.value })} />
            </label>
            <div className="form-actions form-wide">
              <button type="button" className="btn" onClick={() => setModal(null)}>Cancel</button>
              <button type="submit" className="btn btn-primary" disabled={busy}>
                {busy ? 'Saving…' : 'Save Configuration'}
              </button>
            </div>
          </form>
        </Modal>
      )}
    </>
  );
}
