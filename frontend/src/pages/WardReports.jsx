import { useState } from 'react';
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { BedDouble, Download, Printer } from 'lucide-react';
import api from '../services/api.js';
import useAsync from '../hooks/useAsync.js';
import { Badge, ErrorState, PageHeader, StatCard, StatSkeleton, TableSkeleton } from '../components/ui.jsx';
import { fmtDateTime } from '../utils/format.js';

const iso = (d) => d.toISOString().slice(0, 10);

const CHART_TOOLTIP_STYLE = {
  backgroundColor: 'var(--surface)',
  border: '1px solid var(--border)',
  borderRadius: '10px',
  color: 'var(--text)',
  boxShadow: 'var(--shadow-md)',
  fontSize: '0.82rem',
};

function exportCsv(rows) {
  if (!rows?.length) return;
  const cols = Object.keys(rows[0]);
  const esc = (v) => `"${String(v ?? '').replace(/"/g, '""')}"`;
  const csv = [cols.join(','), ...rows.map((r) => cols.map((c) => esc(r[c])).join(','))].join('\n');
  const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = 'ward-occupancy-report.csv';
  document.body.appendChild(a);
  a.click();
  a.remove();
}

export default function WardReports() {
  const [range, setRange] = useState({ from: iso(new Date(Date.now() - 29 * 864e5)), to: iso(new Date()) });
  const { data, loading, error, reload } = useAsync(
    () => api.get('/wards/reports/', { params: range }).then((r) => r.data),
    [range.from, range.to]
  );

  const s = data?.summary;
  const rows = data?.ward_breakdown || [];

  return (
    <>
      <PageHeader title="Ward & Bed Utilization Reports" subtitle="Ward-wise occupancy, bed turnover, average length of stay (ALOS), and maintenance analytics">
        {rows.length > 0 && (
          <button type="button" className="btn btn-sm" onClick={() => exportCsv(rows)}>
            <Download size={14} /> Export CSV
          </button>
        )}
        <button type="button" className="btn btn-sm" onClick={() => window.print()}>
          <Printer size={14} /> Print
        </button>
      </PageHeader>

      <div className="card" style={{ padding: '0.85rem 1.1rem' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.75rem' }}>
          <span className="muted small">Occupancy excludes beds currently under maintenance.</span>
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
          <StatSkeleton count={6} />
          <div className="card"><TableSkeleton rows={5} cols={7} /></div>
        </>
      ) : error ? (
        <ErrorState message={error} onRetry={reload} />
      ) : (
        <>
          <div className="stat-grid">
            <StatCard label="Total Beds" value={s.total} icon={BedDouble} />
            <StatCard label="Live Occupancy" value={`${s.occupancy_percent}%`} tone="info" />
            <StatCard label="Period Admissions" value={s.period_admissions} tone="success" />
            <StatCard label="Period Discharges" value={s.period_discharges} />
            <StatCard label="Avg Length of Stay" value={`${s.avg_length_of_stay_days} days`} />
            <StatCard label="Open Maintenance" value={s.open_maintenance_tickets} tone={s.open_maintenance_tickets > 0 ? 'warning' : 'success'} />
          </div>

          <div className="card">
            <div className="widget-head">
              <h3>Ward-wise Bed Capacity & Occupancy</h3>
            </div>
            <ResponsiveContainer width="100%" height={250}>
              <BarChart data={rows}>
                <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
                <XAxis dataKey="name" tick={{ fill: 'var(--muted)', fontSize: 12 }} />
                <YAxis allowDecimals={false} tick={{ fill: 'var(--muted)', fontSize: 12 }} />
                <Tooltip contentStyle={CHART_TOOLTIP_STYLE} />
                <Legend />
                <Bar dataKey="occupied" stackId="a" name="Occupied" fill="var(--danger)" />
                <Bar dataKey="available" stackId="a" name="Available" fill="var(--secondary)" />
                <Bar dataKey="cleaning" stackId="a" name="Cleaning" fill="var(--accent)" />
                <Bar dataKey="maintenance" stackId="a" name="Maintenance" fill="var(--muted)" />
              </BarChart>
            </ResponsiveContainer>
          </div>

          <div className="card table-card">
            <div className="widget-head pad"><h3>Ward Utilization Breakdown</h3></div>
            <div className="table-scroll">
              <table className="table">
                <thead>
                  <tr>
                    <th>Ward</th>
                    <th>Total</th>
                    <th>Operational</th>
                    <th>Available</th>
                    <th>Occupied</th>
                    <th>Cleaning</th>
                    <th>Maint.</th>
                    <th>Occupancy %</th>
                    <th>Period Allocations</th>
                  </tr>
                </thead>
                <tbody>
                  {rows.map((w) => (
                    <tr key={w.ward_id}>
                      <td><strong>{w.name}</strong> <small className="muted">({w.code})</small></td>
                      <td className="tabular">{w.total_beds}</td>
                      <td className="tabular">{w.operational_beds}</td>
                      <td className="tabular" style={{ color: 'var(--success)' }}>{w.available}</td>
                      <td className="tabular" style={{ color: 'var(--danger)' }}>{w.occupied}</td>
                      <td className="tabular">{w.cleaning}</td>
                      <td className="tabular">{w.maintenance}</td>
                      <td className="tabular strong">{w.occupancy_percent}%</td>
                      <td className="tabular">{w.allocations_in_period}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {data.maintenance_logs?.length > 0 && (
            <div className="card table-card">
              <div className="widget-head pad"><h3>Recent Maintenance Events</h3></div>
              <div className="table-scroll">
                <table className="table compact">
                  <thead>
                    <tr>
                      <th>Bed</th>
                      <th>Ward</th>
                      <th>Reason</th>
                      <th>Status</th>
                      <th>Reported By</th>
                      <th>Started</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.maintenance_logs.map((m) => (
                      <tr key={m.id}>
                        <td className="mono strong">{m.bed_number}</td>
                        <td>{m.ward}</td>
                        <td>{m.reason}</td>
                        <td><Badge value={m.status} tone={m.status === 'open' ? 'warning' : 'success'} /></td>
                        <td>{m.reported_by}</td>
                        <td className="muted">{fmtDateTime(m.started_at)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </>
      )}
    </>
  );
}
