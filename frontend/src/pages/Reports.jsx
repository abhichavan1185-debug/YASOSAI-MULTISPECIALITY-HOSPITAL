import { useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { Bar, BarChart, CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { BarChart3, Download, Printer } from 'lucide-react';
import api from '../services/api.js';
import useAsync from '../hooks/useAsync.js';
import { EmptyState, ErrorState, Loading, PageHeader, StatCard, StatSkeleton } from '../components/ui.jsx';
import { titleCase } from '../utils/format.js';

const iso = (d) => d.toISOString().slice(0, 10);

const CHART_TOOLTIP_STYLE = {
  backgroundColor: 'var(--surface)',
  border: '1px solid var(--border)',
  borderRadius: '10px',
  color: 'var(--text)',
  boxShadow: 'var(--shadow-md)',
  fontSize: '0.82rem',
};

function exportCsv(filename, rows) {
  if (!rows?.length) return;
  const cols = Object.keys(rows[0]);
  const esc = (v) => `"${String(v ?? '').replace(/"/g, '""')}"`;
  const csv = [cols.join(','), ...rows.map((r) => cols.map((c) => esc(r[c])).join(','))].join('\n');
  const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = `${filename}.csv`;
  document.body.appendChild(a);
  a.click();
  a.remove();
}

function Breakdown({ name, rows }) {
  if (!rows?.length) return null;
  const keys = Object.keys(rows[0]);
  const labelKey = keys.find((k) => typeof rows[0][k] === 'string') || keys[0];
  const valueKey = keys.find((k) => k !== labelKey && !Number.isNaN(Number(rows[0][k]))) || keys[1];
  const data = rows.map((r) => ({ ...r, [valueKey]: Number(r[valueKey]) }));
  return (
    <div className="card">
      <div className="widget-head">
        <h3>{titleCase(name)}</h3>
      </div>
      {valueKey ? (
        <ResponsiveContainer width="100%" height={Math.max(190, rows.length * 30)}>
          <BarChart data={data} layout="vertical" margin={{ left: 24 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
            <XAxis type="number" tick={{ fill: 'var(--muted)', fontSize: 12 }} />
            <YAxis type="category" dataKey={labelKey} width={140} tick={{ fill: 'var(--muted)', fontSize: 12 }} />
            <Tooltip contentStyle={CHART_TOOLTIP_STYLE} />
            <Bar dataKey={valueKey} fill="var(--secondary)" radius={[0, 5, 5, 0]} />
          </BarChart>
        </ResponsiveContainer>
      ) : null}
    </div>
  );
}

function DataRows({ rows }) {
  if (!rows?.length) return <EmptyState title="No rows for this date range" />;
  const cols = Object.keys(rows[0]);
  return (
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
  );
}

export default function Reports() {
  const [params, setParams] = useSearchParams();
  const catalog = useAsync(() => api.get('/reports/').then((r) => r.data), []);
  const [range, setRange] = useState({ from: iso(new Date(Date.now() - 29 * 864e5)), to: iso(new Date()) });
  const selected = params.get('report') || catalog.data?.[0]?.key;
  const report = useAsync(
    () => (selected ? api.get(`/reports/${selected}/`, { params: range }).then((r) => r.data) : Promise.resolve(null)),
    [selected, range.from, range.to]
  );

  if (catalog.loading) return <Loading label="Loading report catalog…" />;
  if (catalog.error) return <ErrorState message={catalog.error} />;

  const r = report.data;
  const setPreset = (days) => setRange({ from: iso(new Date(Date.now() - (days - 1) * 864e5)), to: iso(new Date()) });

  return (
    <>
      <PageHeader title="Reports & Analytics" subtitle="Live clinical, operational, and financial insights from hospital records">
        <button type="button" className="btn btn-sm" onClick={() => setPreset(7)}>7 Days</button>
        <button type="button" className="btn btn-sm" onClick={() => setPreset(30)}>30 Days</button>
        <button type="button" className="btn btn-sm" onClick={() => setPreset(90)}>90 Days</button>
        {r?.rows?.length > 0 && (
          <button type="button" className="btn btn-sm" onClick={() => exportCsv(selected || 'report', r.rows)}>
            <Download size={14} /> Export CSV
          </button>
        )}
        <button type="button" className="btn btn-sm" onClick={() => window.print()}>
          <Printer size={14} /> Print
        </button>
      </PageHeader>

      <div className="card" style={{ padding: '0.85rem 1.1rem' }}>
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.75rem', alignItems: 'center', justifyContent: 'space-between' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.55rem', flexWrap: 'wrap' }}>
            <BarChart3 size={17} color="var(--secondary)" />
            <label style={{ display: 'inline-flex', alignItems: 'center', gap: '0.45rem', fontSize: '0.84rem', fontWeight: 600 }}>
              Report:
              <select value={selected || ''} onChange={(e) => setParams({ report: e.target.value })}>
                {catalog.data.map((c) => (
                  <option key={c.key} value={c.key}>{titleCase(c.key)}</option>
                ))}
              </select>
            </label>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', flexWrap: 'wrap' }}>
            <span className="muted small">From</span>
            <input type="date" value={range.from} max={range.to} onChange={(e) => setRange({ ...range, from: e.target.value })} aria-label="From" />
            <span className="muted small">To</span>
            <input type="date" value={range.to} min={range.from} onChange={(e) => setRange({ ...range, to: e.target.value })} aria-label="To" />
          </div>
        </div>
      </div>

      {report.loading ? (
        <StatSkeleton count={4} />
      ) : report.error ? (
        <ErrorState message={report.error} onRetry={report.reload} />
      ) : r && (
        <>
          <h2 style={{ marginBottom: '0.85rem' }}>{r.title}</h2>
          <div className="stat-grid">
            {Object.entries(r.summary).map(([k, v]) => (
              <StatCard key={k} label={titleCase(k)} value={v} />
            ))}
          </div>
          {r.series &&
            Object.entries(r.series).map(([name, pts]) => (
              <div className="card" key={name}>
                <div className="widget-head">
                  <h3>{titleCase(name)} per day</h3>
                </div>
                {pts.length === 0 ? (
                  <p className="muted">No data in this date range.</p>
                ) : (
                  <ResponsiveContainer width="100%" height={240}>
                    <LineChart data={pts}>
                      <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
                      <XAxis dataKey="date" tickFormatter={(d) => d.slice(5)} tick={{ fill: 'var(--muted)', fontSize: 12 }} />
                      <YAxis tick={{ fill: 'var(--muted)', fontSize: 12 }} />
                      <Tooltip contentStyle={CHART_TOOLTIP_STYLE} />
                      <Line type="monotone" dataKey="value" name={titleCase(name)} stroke="var(--secondary)" strokeWidth={2.5} dot={pts.length < 40} />
                    </LineChart>
                  </ResponsiveContainer>
                )}
              </div>
            ))}
          {r.breakdowns && (
            <div className="grid-2">
              {Object.entries(r.breakdowns).map(([k, rows]) =>
                Array.isArray(rows) && rows.length && typeof rows[0] === 'object' && !('medicine' in rows[0]) && !('item' in rows[0]) ? (
                  <Breakdown key={k} name={k} rows={rows} />
                ) : Array.isArray(rows) && rows.length ? (
                  <div className="card table-card" key={k}>
                    <div className="widget-head pad"><h3>{titleCase(k)}</h3></div>
                    <DataRows rows={rows} />
                  </div>
                ) : null
              )}
            </div>
          )}
          {r.rows && (
            <div className="card table-card">
              <div className="widget-head pad"><h3>Detailed Records</h3></div>
              <DataRows rows={r.rows} />
            </div>
          )}
        </>
      )}
    </>
  );
}
