import { useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  ArrowLeftRight,
  BarChart3,
  BedDouble,
  CheckCircle2,
  ClipboardCheck,
  FileText,
  IndianRupee,
  LogOut,
  RefreshCw,
  Search,
  Sparkles,
  UserPlus,
  Wrench,
} from 'lucide-react';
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
  StatSkeleton,
} from '../components/ui.jsx';
import { fmtDate, fmtDateTime, money, titleCase } from '../utils/format.js';

const STATUSES = ['available', 'occupied', 'reserved', 'cleaning', 'maintenance'];

export default function BedBoard() {
  const { hasRole } = useAuth();
  const toast = useToast();
  const navigate = useNavigate();
  const canAdmitOrTransfer = hasRole('hospital_admin', 'doctor', 'nurse', 'receptionist');
  const canMaintainOrClean = hasRole('hospital_admin', 'nurse');
  const isAdmin = hasRole('hospital_admin', 'super_admin');

  const { data, loading, error, reload } = useAsync(
    () => api.get('/wards/overview/').then((r) => r.data),
    []
  );

  const [wardFilter, setWardFilter] = useState('all');
  const [statusFilter, setStatusFilter] = useState('all');
  const [search, setSearch] = useState('');
  const [selectedBed, setSelectedBed] = useState(null);
  const [actionTab, setActionTab] = useState(''); // 'admit' | 'assign' | 'transfer' | 'maintenance' | 'complete_maint' | 'reserve'
  const [form, setForm] = useState({});
  const [doctors, setDoctors] = useState([]);
  const [departments, setDepartments] = useState([]);
  const [unassignedAdms, setUnassignedAdms] = useState([]);
  const [msg, setMsg] = useState(null);
  const [busy, setBusy] = useState(false);

  const loadAuxData = async () => {
    try {
      const [docRes, deptRes, admRes] = await Promise.all([
        api.get('/doctors/doctors/', { params: { page_size: 100 } }),
        api.get('/departments/departments/', { params: { page_size: 100, is_active: true } }),
        api.get('/admissions/admissions/', { params: { status: 'admitted', page_size: 100 } }),
      ]);
      setDoctors(docRes.data.results || []);
      setDepartments(deptRes.data.results || []);
      setUnassignedAdms((admRes.data.results || []).filter((a) => !a.bed));
    } catch {
      /* ignore aux load errors for read-only roles */
    }
  };

  const openBedModal = (bed) => {
    setSelectedBed(bed);
    setForm({ admission_type: 'planned' });
    if (bed.status === 'available') setActionTab('admit');
    else if (bed.status === 'occupied') setActionTab('summary');
    else if (bed.status === 'maintenance') setActionTab('complete_maint');
    else setActionTab('summary');
    if (canAdmitOrTransfer) loadAuxData();
  };

  const closeBedModal = () => {
    setSelectedBed(null);
    setActionTab('');
    setForm({});
  };

  const runAction = async (fn, okMsg) => {
    setBusy(true);
    setMsg(null);
    try {
      await fn();
      toast.success(okMsg);
      closeBedModal();
      reload();
    } catch (e) {
      setMsg({ tone: 'danger', text: errorMessage(e) });
    } finally {
      setBusy(false);
    }
  };

  const setup60Beds = async () => {
    setBusy(true);
    try {
      const { data: res } = await api.post('/wards/setup-60-beds/');
      toast.success(`60-bed setup verified (+${res.created_beds} new beds; standard total: ${res.standard_beds_total}).`);
      reload();
    } catch (e) {
      setMsg({ tone: 'danger', text: errorMessage(e) });
    } finally {
      setBusy(false);
    }
  };

  const openIpdBill = async (admissionId) => {
    setBusy(true);
    try {
      const { data: inv } = await api.post('/billing/invoices/generate-ipd/', { admission: admissionId });
      toast.success(`IPD invoice ${inv.invoice_number} synced.`);
      navigate(`/invoices/${inv.id}`);
    } catch (e) {
      setMsg({ tone: 'danger', text: errorMessage(e) });
    } finally {
      setBusy(false);
    }
  };

  const initiateDischarge = async (admissionId) => {
    setBusy(true);
    try {
      await api.post('/discharge/discharge-requests/initiate/', { admission: admissionId, remarks: 'Initiated from Bed Board' });
      toast.success('Discharge initiated. Doctor approval & billing clearance required before bed release.');
      closeBedModal();
      reload();
    } catch (e) {
      setMsg({ tone: 'danger', text: errorMessage(e) });
    } finally {
      setBusy(false);
    }
  };

  const summary = data?.summary;
  const wards = data?.wards || [];
  const allAvailableBeds = useMemo(
    () =>
      wards.flatMap((w) =>
        w.beds
          .filter((b) => ['available', 'reserved'].includes(b.status) && b.id !== selectedBed?.id)
          .map((b) => ({ ...b, ward_name: w.name }))
      ),
    [wards, selectedBed]
  );

  if (loading && !data) {
    return (
      <>
        <PageHeader title="Ward & Bed Management" subtitle="Loading live 60-bed hospital layout…" />
        <StatSkeleton count={6} />
      </>
    );
  }
  if (error) return <ErrorState message={error} onRetry={reload} />;

  const q = search.trim().toLowerCase();

  return (
    <>
      <PageHeader
        title="Ward & 60-Bed Operations Console"
        subtitle={summary?.occupancy_formula || 'Live database occupancy across configured hospital wards'}
      >
        {isAdmin && (
          <button type="button" className="btn" disabled={busy} onClick={setup60Beds}>
            <Sparkles size={15} /> Verify 60-Bed Setup
          </button>
        )}
        <button type="button" className="btn" onClick={() => navigate('/wards/maintenance')}>
          <Wrench size={15} /> Maintenance
        </button>
        <button type="button" className="btn" onClick={() => navigate('/wards/reports')}>
          <BarChart3 size={15} /> Ward Reports
        </button>
        <button type="button" className="btn" onClick={reload} disabled={loading}>
          <RefreshCw size={15} className={loading ? 'spin' : ''} /> Refresh
        </button>
      </PageHeader>

      {msg && <Alert tone={msg.tone}>{msg.text}</Alert>}

      <div className="stat-grid">
        <StatCard label="Total Beds" value={summary.total} icon={BedDouble} hint={`${summary.operational} operational`} />
        <StatCard label="Available" value={summary.available} tone="success" icon={CheckCircle2} />
        <StatCard label="Occupied" value={summary.occupied} tone="danger" icon={BedDouble} hint={`${summary.occupancy_percent}% occupancy`} />
        <StatCard label="Reserved" value={summary.reserved} tone="warning" icon={ClipboardCheck} />
        <StatCard label="Cleaning / Turnover" value={summary.cleaning} tone="info" icon={Sparkles} />
        <StatCard label="Maintenance" value={summary.maintenance} tone="neutral" icon={Wrench} hint={`Today: ${summary.today_admissions} adm / ${summary.today_discharges} disch`} />
      </div>

      {/* Filters Bar */}
      <div className="card" style={{ padding: '0.85rem 1.1rem' }}>
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.75rem', alignItems: 'center', justifyContent: 'space-between' }}>
          <div style={{ display: 'flex', gap: '0.45rem', flexWrap: 'wrap', alignItems: 'center' }}>
            <button type="button" className={`chip-btn ${wardFilter === 'all' ? 'active' : ''}`} onClick={() => setWardFilter('all')}>
              All Wards ({summary.total})
            </button>
            {wards.map((w) => (
              <button
                key={w.id}
                type="button"
                className={`chip-btn ${String(wardFilter) === String(w.id) ? 'active' : ''}`}
                onClick={() => setWardFilter(w.id)}
              >
                {w.name} ({w.counts.occupied || 0}/{w.total})
              </button>
            ))}
          </div>

          <div className="input-icon-wrap">
            <Search size={15} />
            <input
              className="search-input"
              placeholder="Search bed #, patient, or ID…"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>
        </div>

        <div className="legend" style={{ marginTop: '0.75rem', marginBottom: 0 }}>
          <button type="button" className={`chip-btn ${statusFilter === 'all' ? 'active' : ''}`} onClick={() => setStatusFilter('all')}>
            All Statuses
          </button>
          {STATUSES.map((s) => (
            <button key={s} type="button" className={`chip-btn ${statusFilter === s ? 'active' : ''}`} onClick={() => setStatusFilter(s)}>
              {titleCase(s)} ({summary[s] || 0})
            </button>
          ))}
        </div>
      </div>

      {wards.length === 0 && <EmptyState title="No wards configured" hint="Click Verify 60-Bed Setup to create the initial 5 wards and 60 beds." />}

      {wards
        .filter((w) => wardFilter === 'all' || String(wardFilter) === String(w.id))
        .map((w) => {
          const beds = w.beds.filter((b) => {
            if (statusFilter !== 'all' && b.status !== statusFilter) return false;
            if (q) {
              const hay = `${b.bed_number} ${b.admission?.patient || ''} ${b.admission?.patient_id || ''} ${b.admission?.admission_no || ''}`.toLowerCase();
              if (!hay.includes(q)) return false;
            }
            return true;
          });
          if ((statusFilter !== 'all' || q) && beds.length === 0) return null;

          return (
            <div className="card" key={w.id}>
              <div className="widget-head">
                <div>
                  <h3 style={{ display: 'inline-flex', alignItems: 'center', gap: '0.5rem', flexWrap: 'wrap' }}>
                    {w.name}
                    <span className="badge badge-neutral">{titleCase(w.ward_type)}</span>
                    <span className="meta-chip mono">{w.code}</span>
                  </h3>
                  <div className="muted small">
                    Floor {w.floor || '—'}
                    {w.in_charge ? ` · In-charge: ${w.in_charge}` : ''}
                    {' · '}
                    {w.counts.occupied || 0}/{w.operational} operational occupied ({w.occupancy_percent}%) · {w.counts.available || 0} free
                  </div>
                </div>
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem' }}>
                  <div className="occupancy-bar" title={`${w.occupancy_percent}% occupied`}>
                    <div
                      className="occupancy-fill"
                      style={{ width: `${Math.min(100, w.occupancy_percent)}%`, background: w.occupancy_percent >= 85 ? 'var(--danger)' : 'var(--secondary)' }}
                    />
                  </div>
                  <strong className="small tabular">{w.occupancy_percent}%</strong>
                </div>
              </div>

              <div className="beds">
                {beds.map((b) => (
                  <div
                    key={b.id}
                    role="button"
                    tabIndex={0}
                    onClick={() => openBedModal(b)}
                    onKeyDown={(e) => e.key === 'Enter' && openBedModal(b)}
                    className={`bed bed-${b.status} clickable`}
                  >
                    <div className="bed-head">
                      <strong className="mono">{b.bed_number}</strong>
                      <Badge value={b.status} />
                    </div>
                    <div className="muted" style={{ fontSize: '0.73rem' }}>
                      {titleCase(b.bed_type)} · {money(b.daily_charge)}/day
                    </div>
                    {b.admission ? (
                      <div style={{ display: 'grid', gap: '0.12rem', marginTop: '0.15rem' }}>
                        <strong style={{ fontSize: '0.82rem' }}>{b.admission.patient}</strong>
                        <small className="muted mono" style={{ fontSize: '0.71rem' }}>
                          {b.admission.patient_id} · {b.admission.admission_no}
                        </small>
                        <small className="muted" style={{ fontSize: '0.72rem' }}>{b.admission.doctor}</small>
                        {b.admission.discharge_status && (
                          <small style={{ fontSize: '0.71rem', fontWeight: 600, color: 'var(--warning)' }}>
                            Discharge: {titleCase(b.admission.discharge_status)}
                            {Number(b.admission.outstanding_balance || 0) <= 0 ? ' · Paid' : ` · Due ${money(b.admission.outstanding_balance)}`}
                          </small>
                        )}
                      </div>
                    ) : b.maintenance ? (
                      <small style={{ fontSize: '0.74rem', color: 'var(--warning)' }}>
                        Maint: {b.maintenance.reason.slice(0, 32)}
                      </small>
                    ) : (
                      <small className="muted">{titleCase(b.status)}</small>
                    )}
                  </div>
                ))}
              </div>
            </div>
          );
        })}

      {/* BED DETAIL & ACTION MODAL */}
      {selectedBed && (
        <Modal
          title={`${selectedBed.ward_name} · Bed ${selectedBed.bed_number}`}
          onClose={closeBedModal}
          wide
        >
          <div style={{ display: 'grid', gap: '1rem' }}>
            <div className="card card-subtle" style={{ margin: 0, padding: '0.85rem 1rem' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.6rem' }}>
                <div style={{ display: 'flex', gap: '0.5rem', alignItems: 'center', flexWrap: 'wrap' }}>
                  <Badge value={selectedBed.status} />
                  <span className="meta-chip">{titleCase(selectedBed.bed_type)}</span>
                  <span className="meta-chip tabular">Room: {money(selectedBed.daily_charge)}/day</span>
                  <span className="meta-chip tabular">Nursing: {money(selectedBed.nursing_charge_per_day)}/day</span>
                </div>
                {selectedBed.status === 'cleaning' && (canMaintainOrClean || canAdmitOrTransfer) && (
                  <button
                    type="button"
                    className="btn btn-sm btn-primary"
                    disabled={busy}
                    onClick={() => runAction(() => api.post(`/wards/beds/${selectedBed.id}/complete-cleaning/`, {}), `Bed ${selectedBed.bed_number} cleaned and marked available.`)}
                  >
                    <CheckCircle2 size={14} /> Complete Cleaning (Mark Available)
                  </button>
                )}
              </div>
            </div>

            {/* OCCUPIED DETAILS */}
            {selectedBed.admission && (
              <div className="card" style={{ margin: 0 }}>
                <div className="widget-head">
                  <h3>Current Inpatient Allocation</h3>
                  <span className="mono badge badge-info">{selectedBed.admission.admission_no}</span>
                </div>
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(190px, 1fr))', gap: '0.7rem', fontSize: '0.85rem' }}>
                  <div><span className="muted">Patient:</span> <strong>{selectedBed.admission.patient}</strong> ({selectedBed.admission.patient_id})</div>
                  <div><span className="muted">Doctor:</span> <strong>{selectedBed.admission.doctor}</strong></div>
                  <div><span className="muted">Department:</span> <strong>{selectedBed.admission.department}</strong></div>
                  <div><span className="muted">Admitted:</span> <strong>{fmtDateTime(selectedBed.admission.admitted_at)}</strong></div>
                  <div><span className="muted">Expected Discharge:</span> <strong>{selectedBed.admission.expected_discharge_date ? fmtDate(selectedBed.admission.expected_discharge_date) : 'Not set'}</strong></div>
                  <div>
                    <span className="muted">Discharge Status:</span>{' '}
                    {selectedBed.admission.discharge_status ? <Badge value={selectedBed.admission.discharge_status} /> : <span className="muted">Active Stay</span>}
                  </div>
                  <div>
                    <span className="muted">IPD Billing Balance:</span>{' '}
                    {Number(selectedBed.admission.outstanding_balance || 0) <= 0 ? (
                      <strong style={{ color: 'var(--success)' }}>Paid / ₹0.00</strong>
                    ) : (
                      <strong style={{ color: 'var(--danger)' }}>{money(selectedBed.admission.outstanding_balance)} Due</strong>
                    )}
                  </div>
                </div>

                <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap', marginTop: '1rem', borderTop: '1px solid var(--border)', paddingTop: '0.85rem' }}>
                  <button type="button" className="btn btn-sm" onClick={() => navigate(`/patients/${selectedBed.admission.patient_pk}/record`)}>
                    <FileText size={14} /> Patient Record
                  </button>
                  {hasRole('hospital_admin', 'billing_executive', 'accountant', 'receptionist') && (
                    <button type="button" className="btn btn-sm btn-secondary" disabled={busy} onClick={() => openIpdBill(selectedBed.admission.id)}>
                      <IndianRupee size={14} /> View / Sync IPD Bill
                    </button>
                  )}
                  {canAdmitOrTransfer && (
                    <button type="button" className="btn btn-sm" onClick={() => { setForm({ bed: '', reason: '' }); setActionTab('transfer'); }}>
                      <ArrowLeftRight size={14} /> Transfer Bed
                    </button>
                  )}
                  {hasRole('hospital_admin', 'doctor', 'nurse') && !selectedBed.admission.discharge_request_id && (
                    <button type="button" className="btn btn-sm btn-danger-outline" disabled={busy} onClick={() => initiateDischarge(selectedBed.admission.id)}>
                      <LogOut size={14} /> Initiate Discharge
                    </button>
                  )}
                  {selectedBed.admission.discharge_request_id &&
                    selectedBed.admission.discharge_status === 'doctor_approved' &&
                    hasRole('hospital_admin', 'billing_executive') && (
                      <button
                        type="button"
                        className="btn btn-sm btn-primary"
                        disabled={busy}
                        onClick={() =>
                          runAction(
                            () => api.post(`/discharge/discharge-requests/${selectedBed.admission.discharge_request_id}/finalize/`, {}),
                            `Discharge finalized and bed ${selectedBed.bed_number} moved to cleaning.`
                          )
                        }
                      >
                        <CheckCircle2 size={14} /> Clear Billing & Complete Discharge
                      </button>
                    )}
                  {selectedBed.admission.discharge_request_id &&
                    selectedBed.admission.discharge_status === 'billing_cleared' &&
                    hasRole('hospital_admin', 'doctor', 'nurse') && (
                      <button
                        type="button"
                        className="btn btn-sm btn-primary"
                        disabled={busy}
                        onClick={() =>
                          runAction(
                            () => api.post(`/discharge/discharge-requests/${selectedBed.admission.discharge_request_id}/complete/`, {}),
                            `Patient discharged and bed ${selectedBed.bed_number} moved to cleaning.`
                          )
                        }
                      >
                        <CheckCircle2 size={14} /> Complete Discharge & Release Bed
                      </button>
                    )}
                  {selectedBed.admission.discharge_request_id && (
                    <button type="button" className="btn btn-sm" onClick={() => navigate('/r/discharge/discharge-requests')}>
                      Manage Discharge ({titleCase(selectedBed.admission.discharge_status)})
                    </button>
                  )}
                </div>
              </div>
            )}

            {selectedBed.status === 'occupied' && !selectedBed.admission && (canMaintainOrClean || canAdmitOrTransfer) && (
              <div className="card" style={{ margin: 0 }}>
                <p className="muted small" style={{ marginBottom: '0.7rem' }}>
                  No active admission is linked to this bed. Release it to clean and reopen for new patients.
                </p>
                <button
                  type="button"
                  className="btn btn-sm btn-primary"
                  disabled={busy}
                  onClick={() =>
                    runAction(
                      () => api.post(`/wards/beds/${selectedBed.id}/release-stale/`, { target_status: 'cleaning' }),
                      `Bed ${selectedBed.bed_number} released to cleaning.`
                    )
                  }
                >
                  <CheckCircle2 size={14} /> Release Discharged / Orphan Bed
                </button>
              </div>
            )}

            {/* TRANSFER FORM */}
            {actionTab === 'transfer' && selectedBed.admission && (
              <form
                className="card form-grid"
                style={{ margin: 0 }}
                onSubmit={(e) => {
                  e.preventDefault();
                  runAction(
                    () => api.post(`/admissions/admissions/${selectedBed.admission.id}/transfer/`, { bed: form.bed, reason: form.reason }),
                    `Patient transferred from ${selectedBed.bed_number}. Old bed moved to cleaning.`
                  );
                }}
              >
                <h4 className="form-wide">Transfer Patient to Another Bed</h4>
                <label className="field form-wide">
                  <span>Destination Bed <b className="req">*</b></span>
                  <select required value={form.bed || ''} onChange={(e) => setForm({ ...form, bed: e.target.value })}>
                    <option value="">Select available or reserved bed…</option>
                    {allAvailableBeds.map((b) => (
                      <option key={b.id} value={b.id}>
                        {b.ward_name} — {b.bed_number} ({titleCase(b.status)}, {money(b.daily_charge)}/day)
                      </option>
                    ))}
                  </select>
                </label>
                <label className="field form-wide">
                  <span>Transfer Reason</span>
                  <input value={form.reason || ''} onChange={(e) => setForm({ ...form, reason: e.target.value })} placeholder="e.g. Step-down from ICU / Room upgrade" />
                </label>
                <div className="form-actions form-wide">
                  <button type="button" className="btn" onClick={() => setActionTab('summary')}>Cancel</button>
                  <button type="submit" className="btn btn-primary" disabled={busy}>Confirm Bed Transfer</button>
                </div>
              </form>
            )}

            {/* AVAILABLE / RESERVED ALLOCATION ACTIONS */}
            {['available', 'reserved'].includes(selectedBed.status) && canAdmitOrTransfer && (
              <div style={{ display: 'grid', gap: '0.75rem' }}>
                <div style={{ display: 'flex', gap: '0.45rem', flexWrap: 'wrap' }}>
                  <button type="button" className={`chip-btn ${actionTab === 'admit' ? 'active' : ''}`} onClick={() => setActionTab('admit')}>
                    <UserPlus size={13} /> Admit Existing Patient
                  </button>
                  <button type="button" className={`chip-btn ${actionTab === 'assign' ? 'active' : ''}`} onClick={() => setActionTab('assign')}>
                    Assign Unassigned Admission ({unassignedAdms.length})
                  </button>
                  {selectedBed.status === 'available' && (
                    <button
                      type="button"
                      className="chip-btn"
                      disabled={busy}
                      onClick={() => runAction(() => api.post(`/wards/beds/${selectedBed.id}/reserve/`, { notes: 'Reserved from Bed Board' }), `Bed ${selectedBed.bed_number} reserved.`)}
                    >
                      Reserve Bed
                    </button>
                  )}
                  {selectedBed.status === 'reserved' && (
                    <button
                      type="button"
                      className="chip-btn"
                      disabled={busy}
                      onClick={() => runAction(() => api.post(`/wards/beds/${selectedBed.id}/release-reservation/`, {}), `Reservation released for ${selectedBed.bed_number}.`)}
                    >
                      Release Reservation
                    </button>
                  )}
                  {selectedBed.status === 'available' && canMaintainOrClean && (
                    <button type="button" className={`chip-btn ${actionTab === 'maintenance' ? 'active' : ''}`} onClick={() => setActionTab('maintenance')}>
                      <Wrench size={13} /> Mark Maintenance
                    </button>
                  )}
                </div>

                {actionTab === 'admit' && (
                  <form
                    className="card form-grid"
                    style={{ margin: 0 }}
                    onSubmit={(e) => {
                      e.preventDefault();
                      runAction(
                        () =>
                          api.post('/admissions/admissions/', {
                            patient: form.patient,
                            attending_doctor: form.attending_doctor,
                            department: form.department,
                            bed: selectedBed.id,
                            admission_type: form.admission_type || 'planned',
                            expected_discharge_date: form.expected_discharge_date || null,
                            provisional_diagnosis: form.provisional_diagnosis || '',
                            reason: form.reason || '',
                          }),
                        `Patient admitted and allocated to bed ${selectedBed.bed_number}.`
                      );
                    }}
                  >
                    <div className="field form-wide">
                      <span>Existing Patient <b className="req">*</b></span>
                      <ReferenceField
                        related="patients/patients"
                        value={form.patient || ''}
                        onChange={(id) => setForm({ ...form, patient: id })}
                        placeholder="Search existing patient by name, phone or ID…"
                      />
                    </div>
                    <label className="field">
                      <span>Attending Doctor <b className="req">*</b></span>
                      <select required value={form.attending_doctor || ''} onChange={(e) => setForm({ ...form, attending_doctor: e.target.value })}>
                        <option value="">Select doctor…</option>
                        {doctors.map((d) => (
                          <option key={d.id} value={d.id}>{d._label}</option>
                        ))}
                      </select>
                    </label>
                    <label className="field">
                      <span>Department <b className="req">*</b></span>
                      <select required value={form.department || ''} onChange={(e) => setForm({ ...form, department: e.target.value })}>
                        <option value="">Select department…</option>
                        {departments.map((d) => (
                          <option key={d.id} value={d.id}>{d.name}</option>
                        ))}
                      </select>
                    </label>
                    <label className="field">
                      <span>Admission Type</span>
                      <select value={form.admission_type || 'planned'} onChange={(e) => setForm({ ...form, admission_type: e.target.value })}>
                        <option value="planned">Planned</option>
                        <option value="emergency">Emergency</option>
                        <option value="transfer_in">Transfer in</option>
                      </select>
                    </label>
                    <label className="field">
                      <span>Expected Discharge Date</span>
                      <input type="date" value={form.expected_discharge_date || ''} onChange={(e) => setForm({ ...form, expected_discharge_date: e.target.value })} />
                    </label>
                    <label className="field form-wide">
                      <span>Provisional Diagnosis</span>
                      <input value={form.provisional_diagnosis || ''} onChange={(e) => setForm({ ...form, provisional_diagnosis: e.target.value })} placeholder="Primary admitting diagnosis…" />
                    </label>
                    <div className="form-actions form-wide">
                      <button type="submit" className="btn btn-primary" disabled={busy || !form.patient}>
                        {busy ? 'Allocating…' : `Admit & Allocate ${selectedBed.bed_number}`}
                      </button>
                    </div>
                  </form>
                )}

                {actionTab === 'assign' && (
                  <form
                    className="card form-grid"
                    style={{ margin: 0 }}
                    onSubmit={(e) => {
                      e.preventDefault();
                      runAction(
                        () => api.post(`/admissions/admissions/${form.admission_id}/assign-bed/`, { bed: selectedBed.id }),
                        `Bed ${selectedBed.bed_number} assigned to admission.`
                      );
                    }}
                  >
                    <label className="field form-wide">
                      <span>Active Unassigned Admission <b className="req">*</b></span>
                      <select required value={form.admission_id || ''} onChange={(e) => setForm({ ...form, admission_id: e.target.value })}>
                        <option value="">Select unassigned admission…</option>
                        {unassignedAdms.map((a) => (
                          <option key={a.id} value={a.id}>{a.admission_no} — {a.patient_label}</option>
                        ))}
                      </select>
                    </label>
                    <div className="form-actions form-wide">
                      <button type="submit" className="btn btn-primary" disabled={busy || !unassignedAdms.length}>
                        Assign Bed {selectedBed.bed_number}
                      </button>
                    </div>
                  </form>
                )}
              </div>
            )}

            {/* CLEANING -> MARK MAINTENANCE */}
            {selectedBed.status === 'cleaning' && canMaintainOrClean && (
              <div>
                <button type="button" className="btn btn-sm" onClick={() => setActionTab('maintenance')}>
                  <Wrench size={14} /> Move to Maintenance Instead
                </button>
              </div>
            )}

            {/* MARK MAINTENANCE FORM */}
            {actionTab === 'maintenance' && canMaintainOrClean && (
              <form
                className="card form-grid"
                style={{ margin: 0 }}
                onSubmit={(e) => {
                  e.preventDefault();
                  runAction(
                    () => api.post(`/wards/beds/${selectedBed.id}/mark-maintenance/`, { reason: form.reason, expected_completion: form.expected_completion || null }),
                    `Bed ${selectedBed.bed_number} placed under maintenance.`
                  );
                }}
              >
                <label className="field form-wide">
                  <span>Maintenance Reason <b className="req">*</b></span>
                  <input required value={form.reason || ''} onChange={(e) => setForm({ ...form, reason: e.target.value })} placeholder="e.g. Oxygen valve repair, bed rail service" />
                </label>
                <label className="field form-wide">
                  <span>Expected Completion</span>
                  <input type="datetime-local" value={form.expected_completion || ''} onChange={(e) => setForm({ ...form, expected_completion: e.target.value })} />
                </label>
                <div className="form-actions form-wide">
                  <button type="submit" className="btn btn-primary" disabled={busy}>Start Maintenance</button>
                </div>
              </form>
            )}

            {/* COMPLETE MAINTENANCE */}
            {selectedBed.status === 'maintenance' && (
              <div className="card" style={{ margin: 0 }}>
                <h4>Active Maintenance Ticket</h4>
                {selectedBed.maintenance ? (
                  <p className="muted small">
                    <strong>Reason:</strong> {selectedBed.maintenance.reason} · <strong>Reported by:</strong> {selectedBed.maintenance.reported_by || 'Staff'} ·{' '}
                    <strong>Started:</strong> {fmtDateTime(selectedBed.maintenance.started_at)}
                  </p>
                ) : (
                  <p className="muted small">Bed is marked under maintenance.</p>
                )}
                {canMaintainOrClean && (
                  <form
                    className="form-grid"
                    onSubmit={(e) => {
                      e.preventDefault();
                      runAction(
                        () => api.post(`/wards/beds/${selectedBed.id}/complete-maintenance/`, { resolution_notes: form.resolution_notes || 'Completed' }),
                        `Maintenance completed; bed ${selectedBed.bed_number} is now available.`
                      );
                    }}
                  >
                    <label className="field form-wide">
                      <span>Resolution Notes</span>
                      <input value={form.resolution_notes || ''} onChange={(e) => setForm({ ...form, resolution_notes: e.target.value })} placeholder="e.g. Oxygen regulator replaced & tested" />
                    </label>
                    <div className="form-actions form-wide">
                      <button type="submit" className="btn btn-primary" disabled={busy}>
                        <CheckCircle2 size={15} /> Complete Maintenance & Reopen Bed
                      </button>
                    </div>
                  </form>
                )}
              </div>
            )}
          </div>
        </Modal>
      )}
    </>
  );
}
