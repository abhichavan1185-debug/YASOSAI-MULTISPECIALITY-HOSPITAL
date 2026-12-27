import { useState } from 'react';
import { BarChart3, Download, Printer } from 'lucide-react';
import api from '../services/api.js';
import useAsync from '../hooks/useAsync.js';
import { EmptyState, ErrorState, PageHeader, StatCard, StatSkeleton, TableSkeleton } from '../components/ui.jsx';
import { titleCase } from '../utils/format.js';

const iso = (d) => d.toISOString().slice(0, 10);

const REPORT_TYPES = [
  ['collections', 'Collections & Receipts'],
  ['invoices', 'Invoices Register'],
  ['outstanding', 'Outstanding Balances'],
  ['refunds', 'Refunds Register'],
  ['opd_ipd', 'OPD vs IPD Billing'],
  ['doctor_department', 'Doctor & Department Billing'],
  ['payment_methods', 'Payment Method Breakdown'],
  ['insurance_claims', 'Insurance & Corporate Claims'],
];

function exportCsv(name, rows) {
  if (!rows?.length) return;
  const cols = Object.keys(rows[0]);
  const esc = (v) => `"${String(v ?? '').replace(/"/g, '""')}"`;
  const csv = [cols.join(','), ...rows.map((r) => cols.map((c) => esc(r[c])).join(','))].join('\n');
  const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = `billing-${name}.csv`;
  document.body.appendChild(a);
  a.click();
  a.remove();
}

export default function BillingReports() {
  const [type, setType] = useState('collections');
  const [range, setRange] = useState({ from: iso(new Date(Date.now() - 29 * 864e5)), to: iso(new Date()) });

  const { data, loading, error, reload } = useAsync(
    () => api.get('/billing/reports/', { params: { type, ...range } }).then((r) => r.data),
    [type, range.from, range.to]
  );

  const rows = data?.rows || [];
  const cols = rows.length ? Object.keys(rows[0]) : [];

  return (
    <>
      <PageHeader title="Billing & Financial Reports" subtitle="Server-computed reports reconciled with verified transactions">
        {rows.length > 0 && (
          <button type="button" className="btn btn-sm" onClick={() => exportCsv(type, rows)}>
            <Download size={14} /> Export CSV
          </button>
        )}
        <button type="button" className="btn btn-sm" onClick={() => window.print()}>
          <Printer size={14} /> Print
        </button>
      </PageHeader>

      <div className="card" style={{ padding: '0.9rem 1.1rem' }}>
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.75rem', alignItems: 'center', justifyContent: 'space-between' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', flexWrap: 'wrap' }}>
            <BarChart3 size={17} color="var(--secondary)" />
            <select value={type} onChange={(e) => setType(e.target.value)} aria-label="Report type">
              {REPORT_TYPES.map(([k, lbl]) => (
                <option key={k} value={k}>{lbl}</option>
              ))}
            </select>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', flexWrap: 'wrap' }}>
            <span className="muted small">From</span>
            <input type="date" value={range.from} max={range.to} onChange={(e) => setRange({ ...range, from: e.target.value })} />
            <span className="muted small">To</span>
            <input type="date" value={range.to} min={range.from} onChange={(e) => setRange({ ...range, to: e.target.value })} />
          </div>
        </div>
      </div>

      {loading && !data ? (
        <>
          <StatSkeleton count={3} />
          <div className="card"><TableSkeleton rows={6} cols={5} /></div>
        </>
      ) : error ? (
        <ErrorState message={error} onRetry={reload} />
      ) : (
        <>
          <div className="stat-grid">
            {Object.entries(data.summary || {}).map(([k, v]) => (
              <StatCard key={k} label={titleCase(k)} value={v} />
            ))}
          </div>

          <div className="card table-card">
            <div className="widget-head pad">
              <h3>{REPORT_TYPES.find(([k]) => k === type)?.[1] || titleCase(type)}</h3>
              <span className="badge badge-neutral tabular">{rows.length} rows</span>
            </div>
            {rows.length === 0 ? (
              <EmptyState title="No transactions in selected date range" />
            ) : (
              <div className="table-scroll">
                <table className="table">
                  <thead>
                    <tr>
                      {cols.map((c) => (
                        <th key={c}>{titleCase(c)}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {rows.map((r, i) => (
                      <tr key={i}>
                        {cols.map((c) => (
                          <td key={c} className="tabular">{String(r[c] ?? '—')}</td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </>
      )}
    </>
  );
}
