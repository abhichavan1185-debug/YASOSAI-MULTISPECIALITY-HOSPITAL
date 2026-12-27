export const money = (v) => (v === null || v === undefined || v === '' ? '—' : `₹${Number(v).toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`);
export const fmtDate = (v) => (v ? new Date(v).toLocaleDateString('en-IN', { day: '2-digit', month: 'short', year: 'numeric' }) : '—');
export const fmtDateTime = (v) => (v ? new Date(v).toLocaleString('en-IN', { day: '2-digit', month: 'short', hour: '2-digit', minute: '2-digit' }) : '—');
export const today = () => new Date().toISOString().slice(0, 10);
export const titleCase = (s) => String(s || '').replace(/[_-]/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase());
export const toneFor = (v) => {
  const s = String(v).toLowerCase();
  if (['paid', 'completed', 'verified', 'available', 'approved', 'settled', 'processed', 'dispensed', 'normal', 'confirmed', 'discharged', 'true', 'reported', 'recovered', 'success'].includes(s)) return 'success';
  if (['cancelled', 'critical', 'rejected', 'failed', 'missed', 'refused', 'deceased', 'false', 'no_show', 'high', 'low', 'severe', 'danger', 'overdue'].includes(s)) return 'danger';
  if (['pending', 'pending_verification', 'waiting', 'requested', 'submitted', 'under_review', 'partially_approved', 'open', 'draft', 'partially_paid', 'reserved', 'cleaning', 'scheduled', 'partially_dispensed', 'moderate', 'urgent', 'stat', 'warning'].includes(s)) return 'warning';
  return 'neutral';
};
