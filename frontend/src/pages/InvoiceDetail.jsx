import { useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import {
  Building2,
  CheckCircle2,
  CreditCard,
  FileText,
  ListPlus,
  PlusCircle,
  Printer,
  Receipt,
  ShieldCheck,
  UserRound,
} from 'lucide-react';
import api, { errorMessage, openProtectedPdf } from '../services/api.js';
import useAsync from '../hooks/useAsync.js';
import { useAuth } from '../context/AuthContext.jsx';
import { useToast } from '../context/ToastContext.jsx';
import { Alert, Badge, ErrorState, Loading, Modal, PageHeader } from '../components/ui.jsx';
import { fmtDate, fmtDateTime, money } from '../utils/format.js';

const INVOICE_TYPE_LABELS = {
  opd: 'OPD Consultation Invoice',
  ipd: 'IPD Admission Invoice',
  pharmacy: 'Pharmacy Invoice',
  laboratory: 'Laboratory Invoice',
  radiology: 'Radiology Invoice',
  surgery: 'Surgery Invoice',
  icu: 'ICU Invoice',
  nursing: 'Nursing Charges Invoice',
  emergency: 'Emergency Invoice',
  bed: 'Bed Charges Invoice',
  doctor_consultation: 'Doctor Consultation Invoice',
  procedure: 'Procedure Charges Invoice',
  discharge: 'Discharge Final Bill',
  miscellaneous: 'Miscellaneous Hospital Invoice',
  other: 'Other Invoice',
};

const PAYMENT_METHOD_LABELS = {
  cash: 'Cash',
  upi: 'UPI / QR Code',
  card: 'Card (Debit/Credit)',
  debit_card: 'Debit Card',
  credit_card: 'Credit Card',
  bank_transfer: 'Bank Transfer (NEFT/RTGS)',
  cheque: 'Cheque / DD',
  insurance: 'TPA / Insurance',
  corporate_billing: 'Corporate Billing',
  advance_adjustment: 'Advance Adjustment',
  other: 'Other',
};

export default function InvoiceDetail() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { hasRole } = useAuth();
  const toast = useToast();
  const staffWrite = hasRole('hospital_admin', 'billing_executive', 'accountant', 'receptionist');
  const adminOrAccountant = hasRole('hospital_admin', 'billing_executive', 'accountant');

  const { data, loading, error, reload } = useAsync(async () => {
    const [inv, items, pays, cns, catalogue] = await Promise.all([
      api.get(`/billing/invoices/${id}/`),
      api.get('/billing/invoice-items/', { params: { invoice: id, page_size: 200 } }),
      api.get('/billing/payments/', { params: { invoice: id, page_size: 100 } }),
      api.get('/billing/credit-notes/', { params: { invoice: id, page_size: 50 } }).catch(() => ({ data: { results: [] } })),
      api.get('/billing/service-charges/', { params: { is_active: true, page_size: 200 } }).catch(() => ({ data: { results: [] } })),
    ]);

    let advanceBalance = '0.00';
    if (inv.data?.patient) {
      try {
        const advRes = await api.get(`/billing/advance-balance/${inv.data.patient}/`);
        advanceBalance = advRes.data?.advance_balance || '0.00';
      } catch {
        advanceBalance = '0.00';
      }
    }

    return {
      inv: inv.data,
      items: items.data.results,
      pays: pays.data.results,
      creditNotes: cns.data.results || [],
      catalogue: catalogue.data.results || [],
      advanceBalance,
    };
  }, [id]);

  const [dialog, setDialog] = useState(null);
  const [form, setForm] = useState({});
  const [msg, setMsg] = useState(null);
  const [busy, setBusy] = useState(false);

  if (loading && !data) return <Loading label="Loading tax invoice…" />;
  if (error) return <ErrorState message={error} onRetry={reload} />;
  const { inv, items, pays, creditNotes, catalogue, advanceBalance } = data;
  const open = !['cancelled', 'paid', 'refunded'].includes(inv.status);

  const run = async (fn, ok) => {
    setBusy(true);
    try {
      await fn();
      setMsg({ tone: 'success', text: ok });
      toast.success(ok);
      setDialog(null);
      setForm({});
      reload();
    } catch (e) {
      setMsg({ tone: 'danger', text: errorMessage(e) });
    } finally {
      setBusy(false);
    }
  };

  const submit = (e) => {
    e.preventDefault();
    if (dialog === 'catalogue') {
      return run(
        () =>
          api.post(`/billing/invoices/${inv.id}/add-catalogue-item/`, {
            service_charge: form.service_charge,
            quantity: form.quantity || 1,
            discount_amount: form.discount_amount || 0,
          }),
        'Service catalogue item added with server pricing & GST.'
      );
    }
    if (dialog === 'item') {
      return run(
        () =>
          api.post('/billing/invoice-items/', {
            invoice: inv.id,
            category: form.category || 'consultation',
            description: form.description,
            hsn_sac: form.hsn_sac || '999312',
            quantity: form.quantity || 1,
            unit_price: form.unit_price,
            discount_amount: form.discount_amount || 0,
            tax_type: form.tax_type || 'exempt',
            gst_rate: form.tax_type === 'taxable' ? (form.gst_rate || 18) : 0,
          }),
        'Charge item added with GST calculation.'
      );
    }
    if (dialog === 'payment') {
      return run(
        () =>
          api.post('/billing/payments/', {
            patient: inv.patient,
            invoice: inv.id,
            method: form.method || 'cash',
            amount: form.amount,
            reference: form.reference || '',
            bank_name: form.bank_name || '',
            payment_type: form.type || 'payment',
            verification_status: form.verification_status || 'verified',
            idempotency_key: form.idempotency_key,
          }),
        form.type === 'refund'
          ? 'Refund recorded successfully.'
          : form.verification_status === 'pending_verification'
          ? 'Payment recorded as pending verification.'
          : 'Payment received and receipt generated.'
      );
    }
    if (dialog === 'advance') {
      return run(
        () => api.post(`/billing/invoices/${inv.id}/apply-advance/`, { amount: form.amount }),
        'Advance deposit applied to invoice balance.'
      );
    }
    if (dialog === 'discount') {
      return run(
        () =>
          api.patch(`/billing/invoices/${inv.id}/`, {
            discount_amount: form.discount_amount || 0,
            discount_reason: form.discount_reason || '',
          }),
        'Invoice discount updated and totals recomputed.'
      );
    }
    if (dialog === 'credit_note') {
      return run(
        () =>
          api.post(`/billing/invoices/${inv.id}/credit-note/`, {
            amount: form.amount,
            reason: form.reason || 'Billing correction / fee waiver',
          }),
        'Credit note issued successfully.'
      );
    }
    if (dialog === 'cancel') {
      return run(
        () => api.post(`/billing/invoices/${inv.id}/cancel/`, { reason: form.reason || 'Administrative cancellation' }),
        'Invoice cancelled.'
      );
    }
  };

  const f = (name) => ({
    value: form[name] ?? '',
    onChange: (e) => setForm({ ...form, [name]: e.target.value }),
  });

  return (
    <>
      <div className="card card-accent">
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: '1rem' }}>
          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem', marginBottom: '0.25rem' }}>
              <Building2 size={22} color="var(--secondary)" />
              <h2 style={{ margin: 0, fontSize: '1.3rem' }}>{inv.hospital_name || 'YASOSAI MULTISPECIALITY HOSPITAL'}</h2>
            </div>
            <p style={{ margin: '0.1rem 0', fontWeight: 500, fontSize: '0.88rem' }}>
              Nanded, Maharashtra, India · Center for Advanced Healthcare & Clinical Excellence
            </p>
            <p className="muted small" style={{ margin: '0.15rem 0' }}>
              {inv.hospital_address || 'VIP Road, Near Shivaji Chowk, Nanded - 431602, Maharashtra, India'}
            </p>
            <div style={{ display: 'flex', gap: '1rem', marginTop: '0.45rem', fontSize: '0.8rem', flexWrap: 'wrap' }}>
              <span><strong>GSTIN:</strong> {inv.hospital_gstin || '27AABCY1234D1Z5'}</span>
              <span><strong>Place of Supply:</strong> {inv.place_of_supply || '27-Maharashtra'}</span>
              <span><strong>Jurisdiction:</strong> {inv.is_inter_state ? 'Inter-State (IGST)' : 'Intra-State (CGST + SGST)'}</span>
            </div>
          </div>

          <div style={{ textAlign: 'right' }}>
            <span className="small strong" style={{ textTransform: 'uppercase', letterSpacing: '0.08em', color: 'var(--secondary)' }}>
              {inv.total_tax > 0 ? 'TAX INVOICE' : 'BILL OF SUPPLY / CLINICAL INVOICE'}
            </span>
            <div className="mono strong" style={{ fontSize: '1.4rem' }}>{inv.invoice_number}</div>
            <div className="muted small" style={{ marginTop: '0.2rem' }}>
              Date: <strong>{fmtDate(inv.invoice_date)}</strong> {inv.due_date && <>· Due: <strong>{fmtDate(inv.due_date)}</strong></>}
            </div>
            <div style={{ marginTop: '0.4rem' }}>
              <Badge value={inv.status} />
            </div>
          </div>
        </div>
      </div>

      <PageHeader
        title={`${INVOICE_TYPE_LABELS[inv.invoice_type] || inv.invoice_type.toUpperCase()}`}
        subtitle={`Patient: ${inv.patient_label || 'Patient'} ${inv.doctor_label ? `· Consultant: ${inv.doctor_label}` : ''} ${inv.department_label ? `(${inv.department_label})` : ''}`}
      >
        <button type="button" className="btn" onClick={() => window.print()}>
          <Printer size={15} /> Print View
        </button>
        <button
          type="button"
          className="btn btn-primary"
          onClick={() => openProtectedPdf(`/billing/invoices/${inv.id}/pdf/`).catch((e) => setMsg({ tone: 'danger', text: errorMessage(e) }))}
        >
          <FileText size={16} /> Tax Invoice PDF
        </button>
        <button type="button" className="btn" onClick={() => navigate(`/billing/patient?patient=${inv.patient}`)}>
          <UserRound size={15} /> Patient Account
        </button>

        {staffWrite && inv.status === 'draft' && (
          <button type="button" className="btn btn-secondary" onClick={() => run(() => api.post(`/billing/invoices/${inv.id}/issue/`), 'Invoice issued successfully.')}>
            <CheckCircle2 size={16} /> Issue Invoice
          </button>
        )}

        {adminOrAccountant && !['cancelled', 'draft'].includes(inv.status) && (
          <button
            type="button"
            className="btn"
            onClick={() => {
              const defaultAmt = Number(inv.balance_due) > 0 ? inv.balance_due : (Number(inv.total_amount) > 0 ? inv.total_amount : '100.00');
              setForm({ amount: defaultAmt, reason: 'Billing correction / fee waiver' });
              setDialog('credit_note');
            }}
          >
            Credit Note
          </button>
        )}

        {adminOrAccountant && inv.status !== 'cancelled' && (
          <button type="button" className="btn btn-danger-outline" onClick={() => setDialog('cancel')}>
            Cancel
          </button>
        )}
      </PageHeader>

      {msg && <Alert tone={msg.tone}>{msg.text}</Alert>}

      <div className="card card-subtle" style={{ padding: '0.85rem 1.1rem' }}>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(175px, 1fr))', gap: '0.8rem', fontSize: '0.84rem' }}>
          <div><span className="muted">Category:</span> <strong>{INVOICE_TYPE_LABELS[inv.invoice_type] || inv.invoice_type}</strong></div>
          <div><span className="muted">Reference:</span> <strong>{inv.admission_label || inv.opd_visit_label || inv.appointment_label || 'Direct Bill'}</strong></div>
          <div><span className="muted">Doctor:</span> <strong>{inv.doctor_label || 'Hospital Consultant'}</strong></div>
          <div><span className="muted">Department:</span> <strong>{inv.department_label || 'Multispeciality'}</strong></div>
          <div>
            <span className="muted">Available Advance:</span>{' '}
            <strong className="tabular" style={{ color: Number(advanceBalance) > 0 ? 'var(--success)' : 'inherit' }}>
              {money(advanceBalance)}
            </strong>
          </div>
        </div>
      </div>

      <div className="grid-2" style={{ gridTemplateColumns: 'minmax(0, 1.65fr) minmax(300px, 1fr)', alignItems: 'start' }}>
        <div style={{ display: 'grid', gap: '1rem' }}>
          <div className="card table-card">
            <div className="widget-head pad">
              <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                <Receipt size={17} color="var(--secondary)" />
                <h3 style={{ margin: 0 }}>Itemized Charges & Tax Breakdown</h3>
              </div>
              {staffWrite && open && (
                <div style={{ display: 'flex', gap: '0.45rem', flexWrap: 'wrap' }}>
                  {catalogue.length > 0 && (
                    <button
                      type="button"
                      className="btn btn-sm btn-secondary"
                      onClick={() => {
                        setForm({ service_charge: catalogue[0]?.id || '', quantity: 1, discount_amount: 0 });
                        setDialog('catalogue');
                      }}
                    >
                      <ListPlus size={14} /> Add from Catalogue
                    </button>
                  )}
                  <button
                    type="button"
                    className="btn btn-sm btn-primary"
                    onClick={() => {
                      setForm({ category: 'consultation', hsn_sac: '999312', quantity: 1, tax_type: 'exempt', gst_rate: 0 });
                      setDialog('item');
                    }}
                  >
                    <PlusCircle size={14} /> Custom Charge
                  </button>
                </div>
              )}
            </div>
            <div className="table-scroll">
              <table className="table">
                <thead>
                  <tr>
                    <th>Description</th>
                    <th>HSN/SAC</th>
                    <th>Qty</th>
                    <th>Rate</th>
                    <th>Taxable</th>
                    <th>GST</th>
                    <th>Total</th>
                  </tr>
                </thead>
                <tbody>
                  {items.length === 0 && (
                    <tr>
                      <td colSpan="7" className="muted text-center" style={{ padding: '1.5rem' }}>
                        No charges added yet. Add services from the catalogue or add custom charges.
                      </td>
                    </tr>
                  )}
                  {items.map((i) => (
                    <tr key={i.id}>
                      <td>
                        <strong>{i.description}</strong>
                        <div className="muted small" style={{ textTransform: 'capitalize' }}>{i.category}</div>
                      </td>
                      <td className="mono">{i.hsn_sac || '999312'}</td>
                      <td className="tabular">{i.quantity}</td>
                      <td className="tabular">{money(i.unit_price)}</td>
                      <td className="tabular">{money(i.taxable_amount)}</td>
                      <td>
                        {i.tax_type === 'exempt' ? (
                          <span className="badge badge-success">Exempt</span>
                        ) : (
                          <span className="badge badge-warning">{i.gst_rate}% (₹{i.total_tax})</span>
                        )}
                      </td>
                      <td className="tabular"><strong>{money(i.amount)}</strong></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          <div className="card table-card">
            <div className="widget-head pad">
              <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                <CreditCard size={17} color="var(--secondary)" />
                <h3 style={{ margin: 0 }}>Payments & Receipts</h3>
              </div>
              {staffWrite && inv.status !== 'cancelled' && Number(inv.balance_due) > 0 && (
                <button
                  type="button"
                  className="btn btn-sm btn-primary"
                  onClick={() => {
                    setForm({
                      amount: inv.balance_due,
                      method: 'cash',
                      type: 'payment',
                      verification_status: 'verified',
                      idempotency_key: `PAY-${inv.id}-${Date.now()}-${Math.random().toString(36).slice(2, 7)}`,
                    });
                    setDialog('payment');
                  }}
                >
                  Record Payment
                </button>
              )}
            </div>
            <div className="table-scroll">
              <table className="table">
                <thead>
                  <tr>
                    <th>Receipt #</th>
                    <th>Type</th>
                    <th>Method</th>
                    <th>Status</th>
                    <th>Amount</th>
                    <th>Date</th>
                    <th className="actions-col">Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {pays.length === 0 && (
                    <tr>
                      <td colSpan="7" className="muted text-center" style={{ padding: '1.25rem' }}>
                        No payments recorded for this invoice.
                      </td>
                    </tr>
                  )}
                  {pays.map((p) => (
                    <tr key={p.id}>
                      <td className="mono strong">{p.receipt_number}</td>
                      <td><Badge value={p.payment_type} /></td>
                      <td>{PAYMENT_METHOD_LABELS[p.method] || p.method}</td>
                      <td>
                        <Badge
                          value={p.verification_status}
                          tone={p.verification_status === 'verified' ? 'success' : p.verification_status === 'failed' ? 'danger' : 'warning'}
                        />
                      </td>
                      <td className="tabular">
                        <strong style={{ color: p.payment_type === 'refund' ? 'var(--danger)' : 'var(--success)' }}>
                          {p.payment_type === 'refund' ? `-${money(p.amount)}` : money(p.amount)}
                        </strong>
                      </td>
                      <td className="muted">{fmtDateTime(p.paid_at)}</td>
                      <td className="actions-col">
                        {p.verification_status === 'pending_verification' && adminOrAccountant && (
                          <button
                            type="button"
                            className="btn btn-sm btn-secondary"
                            onClick={() => run(() => api.post(`/billing/payments/${p.id}/verify/`, { verification_status: 'verified' }), 'Payment verified.')}
                          >
                            Verify
                          </button>
                        )}
                        <button type="button" className="btn btn-sm" onClick={() => openProtectedPdf(`/billing/payments/${p.id}/receipt/`)}>
                          PDF
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {creditNotes.length > 0 && (
            <div className="card table-card">
              <div className="widget-head pad">
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                  <ShieldCheck size={17} color="var(--warning)" />
                  <h3 style={{ margin: 0 }}>Credit Notes Issued</h3>
                </div>
              </div>
              <div className="table-scroll">
                <table className="table">
                  <thead>
                    <tr>
                      <th>Credit Note #</th>
                      <th>Reason</th>
                      <th>Amount</th>
                      <th>Date</th>
                    </tr>
                  </thead>
                  <tbody>
                    {creditNotes.map((cn) => (
                      <tr key={cn.id}>
                        <td className="mono strong">{cn.credit_note_number}</td>
                        <td>{cn.reason}</td>
                        <td className="tabular strong" style={{ color: 'var(--warning)' }}>{money(cn.amount)}</td>
                        <td className="muted">{fmtDate(cn.created_at)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </div>

        <div style={{ display: 'grid', gap: '1rem', alignContent: 'start' }}>
          <div className="card" style={{ borderTop: '4px solid var(--secondary)' }}>
            <h3 style={{ marginBottom: '0.9rem' }}>Invoice Financial Summary</h3>
            <dl className="summary">
              <dt>Gross Subtotal</dt>
              <dd>{money(inv.subtotal)}</dd>

              <dt>
                Total Discount{' '}
                {staffWrite && open && (
                  <button
                    type="button"
                    className="link small"
                    onClick={() => {
                      setForm({ discount_amount: inv.discount_amount, discount_reason: inv.discount_reason });
                      setDialog('discount');
                    }}
                  >
                    (edit)
                  </button>
                )}
              </dt>
              <dd style={{ color: Number(inv.discount_amount) > 0 ? 'var(--success)' : 'inherit' }}>
                {Number(inv.discount_amount) > 0 ? `-${money(inv.discount_amount)}` : money(0)}
              </dd>

              <dt>Taxable Amount</dt>
              <dd>{money(inv.total_taxable_amount || '0.00')}</dd>

              {!inv.is_inter_state ? (
                <>
                  <dt>CGST Total</dt>
                  <dd>{money(inv.total_cgst || '0.00')}</dd>
                  <dt>SGST Total</dt>
                  <dd>{money(inv.total_sgst || '0.00')}</dd>
                </>
              ) : (
                <>
                  <dt>IGST Total</dt>
                  <dd>{money(inv.total_igst || '0.00')}</dd>
                </>
              )}

              <dt>Total GST Tax</dt>
              <dd>{money(inv.total_tax || inv.tax_amount || '0.00')}</dd>

              <dt>Exempt Healthcare Services</dt>
              <dd style={{ color: 'var(--success)' }}>{money(inv.total_exempt_amount || '0.00')}</dd>

              {Number(inv.round_off) !== 0 && (
                <>
                  <dt>Round Off Adjustment</dt>
                  <dd>{money(inv.round_off)}</dd>
                </>
              )}

              <dt className="strong" style={{ borderTop: '2px solid var(--border)', paddingTop: '0.65rem', fontSize: '1.05rem', color: 'var(--text)' }}>
                Grand Total (₹)
              </dt>
              <dd className="strong" style={{ borderTop: '2px solid var(--border)', paddingTop: '0.65rem', fontSize: '1.08rem', color: 'var(--secondary)' }}>
                {money(inv.total_amount)}
              </dd>

              <dt>Verified Paid</dt>
              <dd className="strong" style={{ color: 'var(--success)' }}>{money(inv.amount_paid)}</dd>

              <dt className="strong" style={{ fontSize: '1.05rem', paddingTop: '0.35rem', color: 'var(--text)' }}>
                Balance Due
              </dt>
              <dd
                className="strong"
                style={{
                  fontSize: '1.18rem',
                  paddingTop: '0.35rem',
                  color: Number(inv.balance_due) > 0 ? 'var(--danger)' : 'var(--success)',
                }}
              >
                {money(inv.balance_due)}
              </dd>
            </dl>

            {staffWrite && inv.status !== 'cancelled' && (
              <div className="form-actions" style={{ marginTop: '1.2rem', flexDirection: 'column' }}>
                {Number(inv.balance_due) > 0 && (
                  <button
                    type="button"
                    className="btn btn-primary btn-block"
                    onClick={() => {
                      setForm({
                        amount: inv.balance_due,
                        method: 'cash',
                        type: 'payment',
                        verification_status: 'verified',
                        idempotency_key: `PAY-${inv.id}-${Date.now()}-${Math.random().toString(36).slice(2, 7)}`,
                      });
                      setDialog('payment');
                    }}
                  >
                    <CreditCard size={16} /> Record Payment ({money(inv.balance_due)})
                  </button>
                )}

                {Number(inv.balance_due) > 0 && Number(advanceBalance) > 0 && (
                  <button
                    type="button"
                    className="btn btn-secondary btn-block"
                    onClick={() => {
                      setForm({ amount: Math.min(Number(inv.balance_due), Number(advanceBalance)) });
                      setDialog('advance');
                    }}
                  >
                    Apply Advance Deposit ({money(advanceBalance)})
                  </button>
                )}

                {Number(inv.amount_paid) > 0 && (
                  <button
                    type="button"
                    className="btn btn-block"
                    onClick={() => {
                      setForm({
                        type: 'refund',
                        amount: inv.amount_paid,
                        method: 'cash',
                        verification_status: 'verified',
                        idempotency_key: `RFD-${inv.id}-${Date.now()}`,
                      });
                      setDialog('payment');
                    }}
                  >
                    Direct Refund
                  </button>
                )}
              </div>
            )}
          </div>

          <div className="card card-subtle small muted">
            <div style={{ display: 'flex', gap: '0.45rem', alignItems: 'center', marginBottom: '0.35rem', color: 'var(--secondary)' }}>
              <ShieldCheck size={16} />
              <strong>GST Compliance Note</strong>
            </div>
            Clinical healthcare services are exempt under Notification No. 12/2017-Central Tax (Rate). Medicines, consumables, and room rent exceeding ₹5,000/day (non-ICU) apply statutory GST slabs.
          </div>
        </div>
      </div>

      {dialog && (
        <Modal
          title={
            {
              catalogue: 'Add Service from Catalogue',
              item: 'Add Custom Charge Item',
              payment: form.type === 'refund' ? 'Record Patient Refund' : 'Record Payment',
              advance: 'Apply Patient Advance Deposit',
              discount: 'Configure Invoice Discount',
              credit_note: 'Issue Credit Note',
              cancel: 'Cancel Invoice',
            }[dialog]
          }
          onClose={() => setDialog(null)}
          wide={dialog === 'item'}
        >
          <form onSubmit={submit} className="form-grid">
            {dialog === 'catalogue' && (
              <>
                <label className="field form-wide">
                  <span>Service Charge <b className="req">*</b></span>
                  <select required {...f('service_charge')}>
                    {catalogue.map((sc) => (
                      <option key={sc.id} value={sc.id}>
                        {sc.name} ({sc.code}) — {money(sc.price)}
                      </option>
                    ))}
                  </select>
                </label>
                <label className="field">
                  <span>Quantity <b className="req">*</b></span>
                  <input type="number" step="any" min="0.01" required {...f('quantity')} />
                </label>
                <label className="field">
                  <span>Line Discount (₹)</span>
                  <input type="number" step="0.01" min="0" {...f('discount_amount')} />
                </label>
              </>
            )}

            {dialog === 'item' && (
              <>
                <label className="field">
                  <span>Category <b className="req">*</b></span>
                  <select {...f('category')}>
                    <option value="consultation">Consultation (OPD/IPD)</option>
                    <option value="room">Room / Bed Charges</option>
                    <option value="nursing">Nursing Care Charges</option>
                    <option value="laboratory">Laboratory Tests</option>
                    <option value="pharmacy">Pharmacy / Medicines</option>
                    <option value="radiology">Radiology / X-Ray / CT / MRI</option>
                    <option value="procedure">OT / Surgery / Procedure</option>
                    <option value="icu">ICU / Critical Care</option>
                    <option value="emergency">Emergency Care</option>
                    <option value="miscellaneous">Miscellaneous Hospital Charge</option>
                    <option value="other">Other Service</option>
                  </select>
                </label>
                <label className="field">
                  <span>HSN / SAC Code</span>
                  <input {...f('hsn_sac')} placeholder="999312 / 3004" />
                </label>
                <label className="field form-wide">
                  <span>Description <b className="req">*</b></span>
                  <input required {...f('description')} placeholder="e.g. Specialist Consultation, CBC, Dressing" />
                </label>
                <label className="field">
                  <span>Quantity <b className="req">*</b></span>
                  <input type="number" step="any" min="0.01" required {...f('quantity')} />
                </label>
                <label className="field">
                  <span>Unit Price (₹) <b className="req">*</b></span>
                  <input type="number" step="0.01" min="0" required {...f('unit_price')} />
                </label>
                <label className="field">
                  <span>Line Discount (₹)</span>
                  <input type="number" step="0.01" min="0" {...f('discount_amount')} />
                </label>
                <label className="field">
                  <span>GST Classification</span>
                  <select {...f('tax_type')}>
                    <option value="exempt">GST Exempt (0%)</option>
                    <option value="taxable">Taxable (GST Applicable)</option>
                    <option value="zero_rated">Zero Rated (0%)</option>
                  </select>
                </label>
                {form.tax_type === 'taxable' && (
                  <label className="field">
                    <span>GST Rate (%)</span>
                    <select {...f('gst_rate')}>
                      <option value="5">5%</option>
                      <option value="12">12%</option>
                      <option value="18">18%</option>
                      <option value="28">28%</option>
                    </select>
                  </label>
                )}
              </>
            )}

            {dialog === 'payment' && (
              <>
                <label className="field">
                  <span>Payment Method <b className="req">*</b></span>
                  <select {...f('method')}>
                    {Object.entries(PAYMENT_METHOD_LABELS).map(([v, l]) => (
                      <option key={v} value={v}>{l}</option>
                    ))}
                  </select>
                </label>
                <label className="field">
                  <span>Amount (₹) <b className="req">*</b></span>
                  <input type="number" step="0.01" min="0.01" required {...f('amount')} />
                </label>
                {form.type !== 'refund' && (
                  <label className="field">
                    <span>Verification Status</span>
                    <select {...f('verification_status')}>
                      <option value="verified">Verified (Counter / Confirmed Provider)</option>
                      <option value="pending_verification">Pending Verification (Awaiting Settlement)</option>
                    </select>
                  </label>
                )}
                <label className="field">
                  <span>Bank / Card Network</span>
                  <input {...f('bank_name')} placeholder="e.g. SBI, HDFC, ICICI" />
                </label>
                <label className="field form-wide">
                  <span>Reference / Transaction ID</span>
                  <input {...f('reference')} placeholder="UPI UTR / Card Ref / Cheque No" />
                </label>
              </>
            )}

            {dialog === 'advance' && (
              <div className="form-wide">
                <p className="muted" style={{ marginBottom: '0.8rem' }}>
                  Patient has <strong>{money(advanceBalance)}</strong> available in advance deposits.
                </p>
                <label className="field">
                  <span>Amount to apply (₹) <b className="req">*</b></span>
                  <input type="number" step="0.01" min="0.01" max={Math.min(Number(inv.balance_due), Number(advanceBalance))} required {...f('amount')} />
                </label>
              </div>
            )}

            {dialog === 'discount' && (
              <>
                <label className="field">
                  <span>Discount Amount (₹) <b className="req">*</b></span>
                  <input type="number" step="0.01" min="0" required {...f('discount_amount')} />
                </label>
                <label className="field form-wide">
                  <span>Discount Reason</span>
                  <input {...f('discount_reason')} />
                </label>
              </>
            )}

            {dialog === 'credit_note' && (
              <>
                <label className="field">
                  <span>Credit Note Amount (₹) <b className="req">*</b></span>
                  <input type="number" step="0.01" min="0.01" max={Number(inv.total_amount) || undefined} required {...f('amount')} />
                </label>
                <label className="field form-wide">
                  <span>Reason <b className="req">*</b></span>
                  <input required {...f('reason')} />
                </label>
              </>
            )}

            {dialog === 'cancel' && (
              <div className="form-wide">
                <p style={{ color: 'var(--danger)', fontWeight: 600 }}>Cancel Invoice {inv.invoice_number}?</p>
                <label className="field">
                  <span>Cancellation Reason <b className="req">*</b></span>
                  <input required {...f('reason')} />
                </label>
              </div>
            )}

            <div className="form-actions form-wide">
              <button type="button" className="btn" onClick={() => setDialog(null)} disabled={busy}>Cancel</button>
              <button type="submit" className={`btn ${dialog === 'cancel' ? 'btn-danger' : 'btn-primary'}`} disabled={busy}>
                {busy ? 'Processing…' : dialog === 'cancel' ? 'Confirm Cancellation' : 'Save & Update'}
              </button>
            </div>
          </form>
        </Modal>
      )}
    </>
  );
}
