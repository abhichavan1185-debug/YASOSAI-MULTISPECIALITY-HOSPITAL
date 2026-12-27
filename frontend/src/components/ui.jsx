import { useEffect } from 'react';
import { Link } from 'react-router-dom';
import {
  AlertCircle,
  AlertTriangle,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  Inbox,
  Info,
  Loader2,
  RefreshCw,
  X,
} from 'lucide-react';
import { toneFor, titleCase } from '../utils/format.js';

export function Loading({ label = 'Loading…' }) {
  return (
    <div className="state">
      <Loader2 className="spin" size={24} color="var(--secondary)" />
      <span>{label}</span>
    </div>
  );
}

export function Skeleton({ width = '100%', height = 14, className = '' }) {
  return <div className={`skeleton ${className}`} style={{ width, height }} />;
}

export function StatSkeleton({ count = 4 }) {
  return (
    <div className="stat-grid">
      {Array.from({ length: count }).map((_, i) => (
        <div key={i} className="skeleton skeleton-card" />
      ))}
    </div>
  );
}

export function TableSkeleton({ rows = 6, cols = 5 }) {
  return (
    <div className="pad" style={{ display: 'grid', gap: '0.65rem' }}>
      {Array.from({ length: rows }).map((_, r) => (
        <div key={r} style={{ display: 'grid', gridTemplateColumns: `repeat(${cols}, 1fr)`, gap: '0.75rem' }}>
          {Array.from({ length: cols }).map((__, c) => (
            <Skeleton key={c} height={15} />
          ))}
        </div>
      ))}
    </div>
  );
}

export function ErrorState({ message, onRetry }) {
  return (
    <div className="state state-error" role="alert">
      <div className="state-icon"><AlertTriangle size={22} /></div>
      <strong>Unable to load data</strong>
      <span>{message}</span>
      {onRetry && (
        <button className="btn btn-sm" onClick={onRetry}>
          <RefreshCw size={14} /> Try again
        </button>
      )}
    </div>
  );
}

export function EmptyState({ title = 'Nothing to show', hint, icon: Icon = Inbox, action }) {
  return (
    <div className="state">
      <div className="state-icon"><Icon size={22} /></div>
      <strong style={{ color: 'var(--text)' }}>{title}</strong>
      {hint && <span className="muted" style={{ maxWidth: 420 }}>{hint}</span>}
      {action && <div style={{ marginTop: '0.4rem' }}>{action}</div>}
    </div>
  );
}

const ALERT_ICONS = {
  info: Info,
  success: CheckCircle2,
  warning: AlertTriangle,
  danger: AlertCircle,
};

export function Alert({ tone = 'info', children }) {
  const Icon = ALERT_ICONS[tone] || Info;
  return (
    <div className={`alert alert-${tone}`} role={tone === 'danger' ? 'alert' : 'status'}>
      <Icon size={17} style={{ flexShrink: 0, marginTop: 2 }} />
      <div className="alert-body">{children}</div>
    </div>
  );
}

export function Badge({ value, tone }) {
  if (value === null || value === undefined || value === '') return <span className="muted">—</span>;
  const resolvedTone = tone || toneFor(value);
  return (
    <span className={`badge badge-${resolvedTone}`}>
      {typeof value === 'boolean' ? (value ? 'Yes' : 'No') : titleCase(value)}
    </span>
  );
}

export function Breadcrumbs({ items = [] }) {
  if (!items.length) return null;
  return (
    <nav className="breadcrumbs" aria-label="Breadcrumb">
      {items.map((item, idx) => (
        <span key={idx} style={{ display: 'inline-flex', alignItems: 'center', gap: '0.3rem' }}>
          {idx > 0 && <ChevronRight size={12} />}
          {item.to ? <Link to={item.to}>{item.label}</Link> : <span className="current">{item.label}</span>}
        </span>
      ))}
    </nav>
  );
}

export function PageHeader({ title, subtitle, children }) {
  return (
    <div className="page-header">
      <div>
        <h1>{title}</h1>
        {subtitle && <p className="muted">{subtitle}</p>}
      </div>
      {children && <div className="page-actions">{children}</div>}
    </div>
  );
}

export function Modal({ title, onClose, children, wide }) {
  useEffect(() => {
    const onKey = (e) => e.key === 'Escape' && onClose?.();
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [onClose]);

  return (
    <div className="modal-backdrop" onMouseDown={(e) => e.target === e.currentTarget && onClose?.()}>
      <div className={`modal ${wide ? 'modal-wide' : ''}`} role="dialog" aria-modal="true" aria-label={title}>
        <div className="modal-head">
          <h2>{title}</h2>
          <button className="icon-btn" onClick={onClose} aria-label="Close"><X size={18} /></button>
        </div>
        <div className="modal-body">{children}</div>
      </div>
    </div>
  );
}

export function ConfirmDialog({ open, title, message, confirmLabel = 'Confirm', danger = false, busy = false, onConfirm, onCancel }) {
  if (!open) return null;
  return (
    <Modal title={title} onClose={onCancel}>
      <p style={{ margin: '0 0 1.25rem', color: 'var(--text-secondary)', lineHeight: 1.55 }}>{message}</p>
      <div className="form-actions">
        <button type="button" className="btn" onClick={onCancel} disabled={busy}>Cancel</button>
        <button type="button" className={`btn ${danger ? 'btn-danger' : 'btn-primary'}`} onClick={onConfirm} disabled={busy}>
          {busy ? 'Processing…' : confirmLabel}
        </button>
      </div>
    </Modal>
  );
}

export function StatCard({ label, value, tone = 'neutral', icon: Icon, hint, onClick }) {
  return (
    <div className={`stat stat-${tone} ${onClick ? 'clickable' : ''}`} onClick={onClick}>
      <div className="stat-top">
        <span className="stat-label">{label}</span>
        {Icon && <span className="stat-icon"><Icon size={16} /></span>}
      </div>
      <span className="stat-value">{value}</span>
      {hint && <span className="stat-hint">{hint}</span>}
    </div>
  );
}

export function Tabs({ items, active, onChange }) {
  return (
    <div className="tabs" role="tablist">
      {items.map((t) => {
        const Icon = t.icon;
        return (
          <button
            key={t.key}
            role="tab"
            aria-selected={active === t.key}
            className={active === t.key ? 'active' : ''}
            onClick={() => onChange(t.key)}
          >
            {Icon && <Icon size={15} />}
            <span>{t.label}</span>
            {t.count !== undefined && t.count > 0 && <span className="badge badge-neutral">{t.count}</span>}
          </button>
        );
      })}
    </div>
  );
}

export function Pagination({ page, count, pageSize, onPage }) {
  const pages = Math.max(1, Math.ceil(count / pageSize));
  if (count <= pageSize) {
    return (
      <div className="pagination">
        <span className="muted">{count} record{count === 1 ? '' : 's'}</span>
      </div>
    );
  }
  const from = (page - 1) * pageSize + 1;
  const to = Math.min(count, page * pageSize);
  return (
    <div className="pagination">
      <span className="muted tabular">Showing {from}–{to} of {count} records (Page {page} of {pages})</span>
      <div style={{ display: 'flex', gap: '0.4rem' }}>
        <button className="btn btn-sm" disabled={page <= 1} onClick={() => onPage(page - 1)}>
          <ChevronLeft size={14} /> Previous
        </button>
        <button className="btn btn-sm" disabled={page >= pages} onClick={() => onPage(page + 1)}>
          Next <ChevronRight size={14} />
        </button>
      </div>
    </div>
  );
}
