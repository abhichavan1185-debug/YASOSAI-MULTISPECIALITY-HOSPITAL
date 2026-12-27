import { useEffect, useMemo, useRef, useState } from 'react';
import { Link, NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom';
import {
  Bell,
  ChevronDown,
  HeartPulse,
  LogOut,
  Menu,
  Moon,
  PanelLeftClose,
  PanelLeftOpen,
  Plus,
  Search,
  Sun,
  User,
  Zap,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext.jsx';
import { useTheme } from '../context/ThemeContext.jsx';
import { NAV } from '../modules/navigation.js';
import { QUICK_ACTIONS } from '../modules/actions.js';
import api from '../services/api.js';
import { useDebounced } from '../hooks/useAsync.js';
import { fmtDateTime, titleCase } from '../utils/format.js';
import { Breadcrumbs } from '../components/ui.jsx';
import GlobalAIAssistant from '../components/GlobalAIAssistant.jsx';

function initialsOf(name) {
  const parts = String(name || 'Y H').trim().split(/\s+/);
  return ((parts[0]?.[0] || '') + (parts[1]?.[0] || '')).toUpperCase() || 'YH';
}

const STATIC_TITLES = {
  '/dashboard': { title: 'Dashboard', group: 'Overview' },
  '/ai': { title: 'YASOSAI Universal AI Agent', group: 'Overview' },
  '/reports': { title: 'Reports & Analytics', group: 'Overview' },
  '/book-appointment': { title: 'Book Appointment', group: 'Front desk' },
  '/opd-queue': { title: 'OPD Queue', group: 'Front desk' },
  '/bed-board': { title: 'Ward & 60-Bed Operations', group: 'Wards & Beds' },
  '/wards/maintenance': { title: 'Ward & Bed Maintenance', group: 'Wards & Beds' },
  '/wards/reports': { title: 'Ward & Bed Reports', group: 'Wards & Beds' },
  '/prescribe': { title: 'Write Prescription', group: 'Clinical' },
  '/dispense': { title: 'Pharmacy Dispense', group: 'Pharmacy' },
  '/stock': { title: 'Stock Control', group: 'Inventory' },
  '/billing-dashboard': { title: 'Billing & Revenue Overview', group: 'Billing & Finance' },
  '/billing/patient': { title: 'Patient Billing Console', group: 'Billing & Finance' },
  '/billing/insurance': { title: 'Insurance & Corporate Claims', group: 'Billing & Finance' },
  '/billing/refunds': { title: 'Refund Requests & Approvals', group: 'Billing & Finance' },
  '/billing/reports': { title: 'Billing & Financial Reports', group: 'Billing & Finance' },
  '/notifications': { title: 'Notification Center', group: 'Account' },
  '/profile': { title: 'Profile & Security', group: 'Account' },
};

function usePageMeta(pathname, schema) {
  return useMemo(() => {
    if (STATIC_TITLES[pathname]) return STATIC_TITLES[pathname];
    if (pathname.startsWith('/r/')) {
      const key = pathname.replace('/r/', '');
      const meta = schema[key];
      const navItem = NAV.flatMap((g) => g.items.map((i) => ({ ...i, group: g.group }))).find((i) => i.to === pathname);
      return {
        title: meta?.title || navItem?.label || titleCase(key.split('/')[1] || 'Module'),
        group: navItem?.group || titleCase(key.split('/')[0] || 'Hospital'),
      };
    }
    if (pathname.startsWith('/patients/') && pathname.endsWith('/record')) {
      return { title: 'Patient Clinical Record', group: 'Patients' };
    }
    if (pathname.startsWith('/invoices/')) {
      return { title: `Tax Invoice #${pathname.split('/')[2] || ''}`, group: 'Billing' };
    }
    if (pathname.startsWith('/lab/')) {
      return { title: `Lab Workbench #${pathname.split('/')[2] || ''}`, group: 'Diagnostics' };
    }
    return { title: 'YASOSAI Hospital', group: 'Workspace' };
  }, [pathname, schema]);
}

function Sidebar({ open, rail, onToggleRail, onNavigate }) {
  const { user, schema, hasRole, logout } = useAuth();
  const navigate = useNavigate();
  const [collapsed, setCollapsed] = useState({});
  const groups = useMemo(
    () =>
      NAV.map((g) => ({
        ...g,
        items: g.items.filter((i) => i.always || (i.resource ? !!schema[i.resource] : i.roles ? hasRole(...i.roles) : false)),
      })).filter((g) => g.items.length),
    [schema, user, hasRole]
  );

  return (
    <aside className={`sidebar ${open ? 'open' : ''} ${rail ? 'rail' : ''}`}>
      <div className="brand">
        <Link to="/dashboard" className="brand-link" onClick={onNavigate}>
          <span className="brand-mark">
            <HeartPulse size={20} />
          </span>
          <div className="brand-text">
            <strong>YASOSAI</strong>
            <small>Multispeciality Hospital</small>
          </div>
        </Link>
        <button
          type="button"
          className="rail-toggle"
          onClick={onToggleRail}
          aria-label={rail ? 'Expand sidebar' : 'Collapse sidebar'}
          title={rail ? 'Expand sidebar' : 'Collapse sidebar'}
        >
          {rail ? <PanelLeftOpen size={16} /> : <PanelLeftClose size={16} />}
        </button>
      </div>

      <nav className="sidebar-nav" aria-label="Primary navigation">
        {groups.map((g) => (
          <div key={g.group} className="nav-group">
            <button
              type="button"
              className="nav-group-title"
              onClick={() => setCollapsed((c) => ({ ...c, [g.group]: !c[g.group] }))}
            >
              <span>{g.group}</span>
              <ChevronDown size={13} className={collapsed[g.group] ? 'rot' : ''} />
            </button>
            {!collapsed[g.group] &&
              g.items.map((i) => (
                <NavLink
                  key={i.to}
                  to={i.to}
                  onClick={onNavigate}
                  data-tooltip={i.label}
                  className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}
                >
                  {i.icon && <i.icon size={17} style={{ flexShrink: 0 }} />}
                  <span>{i.label}</span>
                </NavLink>
              ))}
          </div>
        ))}
      </nav>

      <div className="sidebar-footer">
        <div
          className="sidebar-user"
          role="button"
          tabIndex={0}
          onClick={() => {
            onNavigate();
            navigate('/profile');
          }}
          onKeyDown={(e) => {
            if (e.key === 'Enter') {
              onNavigate();
              navigate('/profile');
            }
          }}
          title="Open profile"
        >
          <span className="sidebar-avatar">{initialsOf(user.full_name)}</span>
          <div className="sidebar-user-meta">
            <strong>{user.full_name}</strong>
            <small>{titleCase(user.role)}</small>
          </div>
        </div>
        <button
          type="button"
          className="sidebar-logout"
          title="Sign out"
          aria-label="Sign out"
          onClick={async () => {
            await logout();
            navigate('/login');
          }}
        >
          <LogOut size={16} />
        </button>
      </div>
    </aside>
  );
}

function GlobalSearch() {
  const { canRead } = useAuth();
  const [q, setQ] = useState('');
  const [results, setResults] = useState([]);
  const [open, setOpen] = useState(false);
  const term = useDebounced(q, 280);
  const navigate = useNavigate();

  useEffect(() => {
    if (term.length < 2 || !canRead('patients/patients')) {
      setResults([]);
      return;
    }
    api
      .get('/patients/patients/', { params: { q: term, page_size: 6 } })
      .then((r) => setResults(r.data.results || []))
      .catch(() => setResults([]));
  }, [term, canRead]);

  if (!canRead('patients/patients')) return <div className="grow" />;
  return (
    <div className="global-search">
      <Search size={15} />
      <input
        placeholder="Search patients by name, phone or ID…"
        value={q}
        onChange={(e) => {
          setQ(e.target.value);
          setOpen(true);
        }}
        onFocus={() => setOpen(true)}
        onBlur={() => setTimeout(() => setOpen(false), 160)}
      />
      {open && term.length >= 2 && (
        <ul className="search-pop">
          {results.length === 0 && <li className="muted">No patients found</li>}
          {results.map((p) => (
            <li
              key={p.id}
              onMouseDown={() => {
                navigate(`/patients/${p.id}/record`);
                setQ('');
              }}
            >
              <strong>
                {p.first_name} {p.last_name}
              </strong>
              <span className="muted small">
                {p.patient_id} · {p.phone}
              </span>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

function QuickActionsMenu() {
  const { user } = useAuth();
  const [open, setOpen] = useState(false);
  const navigate = useNavigate();
  const actions = QUICK_ACTIONS[user.role] || [];
  if (!actions.length) return null;

  return (
    <div className="popover-wrap">
      <button type="button" className="btn btn-sm" onClick={() => setOpen((o) => !o)} aria-label="Quick actions">
        <Plus size={14} /> <span className="hide-xs">Quick action</span>
      </button>
      {open && (
        <div className="popover small" onMouseLeave={() => setOpen(false)}>
          <div className="popover-head">
            <strong style={{ display: 'inline-flex', alignItems: 'center', gap: '0.35rem' }}>
              <Zap size={14} color="var(--secondary)" /> Quick actions
            </strong>
          </div>
          {actions.map(([label, to]) => (
            <button
              key={to}
              type="button"
              className="popover-item"
              onClick={() => {
                setOpen(false);
                navigate(to);
              }}
            >
              {label}
            </button>
          ))}
        </div>
      )}
    </div>
  );
}

function NotificationBell() {
  const [data, setData] = useState({ results: [], unread_count: 0 });
  const [open, setOpen] = useState(false);
  const navigate = useNavigate();
  const load = () =>
    api
      .get('/notifications/', { params: { page_size: 8 } })
      .then((r) => setData(r.data))
      .catch(() => {});

  useEffect(() => {
    load();
    const t = setInterval(load, 60000);
    return () => clearInterval(t);
  }, []);

  const read = async (n) => {
    if (!n.is_read) await api.post(`/notifications/${n.id}/read/`);
    load();
  };

  return (
    <div className="popover-wrap">
      <button
        type="button"
        className="icon-btn"
        onClick={() => {
          setOpen(!open);
          load();
        }}
        aria-label="Notifications"
        title="Notifications"
      >
        <Bell size={18} />
        {data.unread_count > 0 && <span className="dot">{data.unread_count > 9 ? '9+' : data.unread_count}</span>}
      </button>
      {open && (
        <div className="popover" onMouseLeave={() => setOpen(false)}>
          <div className="popover-head">
            <strong>Notifications</strong>
            <button
              type="button"
              className="link small"
              onClick={async () => {
                await api.post('/notifications/read-all/');
                load();
              }}
            >
              Mark all read
            </button>
          </div>
          {data.results.length === 0 && <div className="muted pad">You are all caught up.</div>}
          {data.results.map((n) => (
            <div key={n.id} className={`notice ${n.is_read ? '' : 'unread'} notice-${n.level}`} onClick={() => read(n)}>
              <strong style={{ fontSize: '0.84rem' }}>{n.title}</strong>
              <span style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>{n.message}</span>
              <small className="muted">{fmtDateTime(n.created_at)}</small>
            </div>
          ))}
          <button
            type="button"
            className="popover-item"
            style={{ justifyContent: 'center', color: 'var(--accent)', fontWeight: 600 }}
            onClick={() => {
              setOpen(false);
              navigate('/notifications');
            }}
          >
            View all notifications
          </button>
        </div>
      )}
    </div>
  );
}

export default function MainLayout() {
  const { user, schema, logout } = useAuth();
  const { theme, toggle } = useTheme();
  const [drawer, setDrawer] = useState(false);
  const [rail, setRail] = useState(() => localStorage.getItem('yh_sidebar_rail') === '1');
  const [menu, setMenu] = useState(false);
  const navigate = useNavigate();
  const loc = useLocation();
  const main = useRef(null);
  const pageMeta = usePageMeta(loc.pathname, schema);

  useEffect(() => {
    setDrawer(false);
    main.current?.scrollTo(0, 0);
  }, [loc.pathname]);

  const toggleRail = () => {
    setRail((r) => {
      const next = !r;
      localStorage.setItem('yh_sidebar_rail', next ? '1' : '0');
      return next;
    });
  };

  return (
    <div className="shell">
      <Sidebar open={drawer} rail={rail} onToggleRail={toggleRail} onNavigate={() => setDrawer(false)} />
      {drawer && <div className="scrim" onClick={() => setDrawer(false)} />}
      <div className="main-col">
        <header className="topbar">
          <button type="button" className="icon-btn menu-btn" onClick={() => setDrawer(true)} aria-label="Open menu">
            <Menu size={20} />
          </button>

          <div className="topbar-context">
            <span className="topbar-title">{pageMeta.title}</span>
            <Breadcrumbs
              items={[
                { label: 'YASOSAI', to: '/dashboard' },
                { label: pageMeta.group },
                { label: pageMeta.title },
              ]}
            />
          </div>

          <GlobalSearch />

          <div className="topbar-actions">
            <span className="campus-pill" title="YASOSAI Multispeciality Hospital — Nanded Campus">
              <span className="campus-dot" /> Nanded Campus
            </span>
            <QuickActionsMenu />
            <button
              type="button"
              className="icon-btn"
              onClick={toggle}
              aria-label="Toggle theme"
              title={theme === 'dark' ? 'Switch to light mode' : 'Switch to dark mode'}
            >
              {theme === 'dark' ? <Sun size={18} /> : <Moon size={18} />}
            </button>
            <NotificationBell />
            <div className="popover-wrap">
              <button type="button" className="profile-btn" onClick={() => setMenu(!menu)}>
                <span className="profile-avatar">{initialsOf(user.full_name)}</span>
                <span>
                  <strong>{user.full_name}</strong>
                  <small>{titleCase(user.role)}</small>
                </span>
                <ChevronDown size={14} color="var(--muted)" />
              </button>
              {menu && (
                <div className="popover small" onMouseLeave={() => setMenu(false)}>
                  <div className="popover-head">
                    <div>
                      <strong style={{ display: 'block', fontSize: '0.84rem' }}>{user.full_name}</strong>
                      <small className="muted">{titleCase(user.role)}</small>
                    </div>
                  </div>
                  <button
                    type="button"
                    className="popover-item"
                    onClick={() => {
                      setMenu(false);
                      navigate('/profile');
                    }}
                  >
                    <User size={15} /> Profile & password
                  </button>
                  <button
                    type="button"
                    className="popover-item"
                    onClick={() => {
                      setMenu(false);
                      navigate('/notifications');
                    }}
                  >
                    <Bell size={15} /> Notifications
                  </button>
                  <button
                    type="button"
                    className="popover-item danger"
                    onClick={async () => {
                      await logout();
                      navigate('/login');
                    }}
                  >
                    <LogOut size={15} /> Sign out
                  </button>
                </div>
              )}
            </div>
          </div>
        </header>
        <main className="content" ref={main}>
          <Outlet />
        </main>
      </div>
      <GlobalAIAssistant />
    </div>
  );
}
