import { Link, useNavigate } from 'react-router-dom';
import { Bar, BarChart, CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import {
  Activity,
  ArrowRight,
  BedDouble,
  CalendarCheck2,
  FlaskConical,
  IndianRupee,
  Pill,
  RefreshCw,
  Siren,
  Stethoscope,
  Users,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext.jsx';
import api from '../services/api.js';
import useAsync from '../hooks/useAsync.js';
import { Badge, EmptyState, ErrorState, PageHeader, StatCard, StatSkeleton, TableSkeleton } from '../components/ui.jsx';
import { DASHBOARD_WIDGETS, QUICK_ACTIONS } from '../modules/actions.js';
import { fmtDate, fmtDateTime, titleCase } from '../utils/format.js';

const TITLES = {
  super_admin: 'Super Administrator Dashboard',
  hospital_admin: 'Hospital Administrator Dashboard',
  doctor: 'Doctor Clinical Dashboard',
  nurse: 'Nursing Station Dashboard',
  receptionist: 'Front Desk Dashboard',
  pharmacist: 'Pharmacy Dashboard',
  lab_technician: 'Laboratory Dashboard',
  billing_executive: 'Billing & Revenue Dashboard',
  accountant: 'Finance Dashboard',
  inventory_manager: 'Inventory Dashboard',
  hr_manager: 'Staff & HR Dashboard',
  patient: 'My Health Portal',
};

function iconForCard(key = '', label = '') {
  const s = `${key} ${label}`.toLowerCase();
  if (s.includes('bed') || s.includes('admit')) return BedDouble;
  if (s.includes('emerg')) return Siren;
  if (s.includes('opd') || s.includes('consult') || s.includes('doctor')) return Stethoscope;
  if (s.includes('appoint')) return CalendarCheck2;
  if (s.includes('revenue') || s.includes('collect') || s.includes('invoice') || s.includes('bill') || s.includes('outstanding')) return IndianRupee;
  if (s.includes('lab') || s.includes('test')) return FlaskConical;
  if (s.includes('pharm') || s.includes('rx') || s.includes('med')) return Pill;
  if (s.includes('patient')) return Users;
  return Activity;
}

const CHART_TOOLTIP_STYLE = {
  backgroundColor: 'var(--surface)',
  border: '1px solid var(--border)',
  borderRadius: '10px',
  color: 'var(--text)',
  boxShadow: 'var(--shadow-md)',
  fontSize: '0.82rem',
};

function show(col, row) {
  const v = row[col];
  if (col.endsWith('_label') || typeof v === 'number') return v ?? '—';
  if (['status', 'priority'].includes(col)) return <Badge value={v} />;
  if (/date$/.test(col)) return fmtDate(v);
  if (/_at$/.test(col)) return fmtDateTime(v);
  return v === null || v === undefined || v === '' ? '—' : String(v);
}

function ListWidget({ widget }) {
  const { data, loading, error, reload } = useAsync(
    () => api.get(`/${widget.endpoint}/`, { params: { page_size: 5, ...widget.params() } }).then((r) => r.data),
    [widget.endpoint]
  );
  return (
    <div className="card table-card">
      <div className="widget-head pad">
        <h3>{widget.title}</h3>
        <Link to={widget.link} className="link small">
          View all <ArrowRight size={13} />
        </Link>
      </div>
      {loading ? (
        <TableSkeleton rows={4} cols={widget.cols.length} />
      ) : error ? (
        <ErrorState message={error} onRetry={reload} />
      ) : data.results.length === 0 ? (
        <EmptyState title="Nothing here right now" hint="Records will appear automatically as hospital activity updates." />
      ) : (
        <div className="table-scroll">
          <table className="table compact">
            <thead>
              <tr>
                {widget.cols.map((c) => (
                  <th key={c}>{titleCase(c.replace(/_label$/, ''))}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {data.results.map((r) => (
                <tr key={r.id}>
                  {widget.cols.map((c) => (
                    <td key={c}>{show(c, r)}</td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

export default function Dashboard() {
  const { user, hasRole } = useAuth();
  const navigate = useNavigate();
  const { data, loading, error, reload } = useAsync(() => api.get('/reports/dashboard/').then((r) => r.data), []);
  const widgets = (DASHBOARD_WIDGETS[user.role] || []).filter((w) => hasRole(...(w.roles || [user.role])));
  const quick = QUICK_ACTIONS[user.role] || [];

  return (
    <>
      <PageHeader
        title={TITLES[user.role] || 'Dashboard'}
        subtitle={`Welcome back, ${user.full_name}. Live operational metrics from the hospital database.`}
      >
        <span className="badge badge-info">{titleCase(user.role)}</span>
        <button type="button" className="btn btn-sm" onClick={reload} disabled={loading}>
          <RefreshCw size={14} className={loading ? 'spin' : ''} /> Refresh
        </button>
      </PageHeader>

      {loading && !data ? (
        <>
          <StatSkeleton count={4} />
          <div className="grid-2">
            <div className="card"><TableSkeleton rows={5} cols={4} /></div>
            <div className="card"><TableSkeleton rows={5} cols={4} /></div>
          </div>
        </>
      ) : error ? (
        <ErrorState message={error} onRetry={reload} />
      ) : (
        <>
          <div className="stat-grid">
            {data.cards.map((c) => (
              <StatCard
                key={c.key}
                label={c.label}
                value={c.value}
                tone={c.tone}
                icon={iconForCard(c.key, c.label)}
              />
            ))}
          </div>

          {quick.length > 0 && (
            <div className="card card-subtle" style={{ padding: '0.75rem 1rem', marginBottom: '1.25rem' }}>
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '0.65rem' }}>
                <span className="small muted" style={{ fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.06em' }}>
                  Quick workflows
                </span>
                <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap' }}>
                  {quick.map(([label, to]) => (
                    <button key={to} type="button" className="btn btn-sm" onClick={() => navigate(to)}>
                      {label} <ArrowRight size={13} />
                    </button>
                  ))}
                </div>
              </div>
            </div>
          )}

          {data.trend && (
            <div className="grid-2">
              <div className="card">
                <div className="widget-head">
                  <h3>OPD Visits — Last 7 Days</h3>
                  <span className="badge badge-neutral">Daily Volume</span>
                </div>
                <ResponsiveContainer width="100%" height={235}>
                  <BarChart data={data.trend}>
                    <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
                    <XAxis dataKey="date" tickFormatter={(d) => d.slice(5)} tick={{ fill: 'var(--muted)', fontSize: 12 }} />
                    <YAxis allowDecimals={false} tick={{ fill: 'var(--muted)', fontSize: 12 }} />
                    <Tooltip contentStyle={CHART_TOOLTIP_STYLE} />
                    <Bar dataKey="opd_visits" name="OPD visits" fill="var(--secondary)" radius={[5, 5, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
              <div className="card">
                <div className="widget-head">
                  <h3>Collections — Last 7 Days (₹)</h3>
                  <span className="badge badge-neutral">INR Cashflow</span>
                </div>
                <ResponsiveContainer width="100%" height={235}>
                  <LineChart data={data.trend}>
                    <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
                    <XAxis dataKey="date" tickFormatter={(d) => d.slice(5)} tick={{ fill: 'var(--muted)', fontSize: 12 }} />
                    <YAxis tick={{ fill: 'var(--muted)', fontSize: 12 }} />
                    <Tooltip contentStyle={CHART_TOOLTIP_STYLE} />
                    <Legend />
                    <Line type="monotone" dataKey="collections" name="Collections (₹)" stroke="var(--accent)" strokeWidth={2.5} dot={{ r: 3 }} activeDot={{ r: 5 }} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>
          )}

          {widgets.length > 0 && (
            <div className="grid-2">
              {widgets.map((w) => (
                <ListWidget key={w.title} widget={w} />
              ))}
            </div>
          )}
        </>
      )}
    </>
  );
}
