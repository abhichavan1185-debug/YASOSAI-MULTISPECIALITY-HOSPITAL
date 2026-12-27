import { useState } from 'react';
import { Bell, CheckCheck } from 'lucide-react';
import api from '../services/api.js';
import useAsync from '../hooks/useAsync.js';
import { useToast } from '../context/ToastContext.jsx';
import { EmptyState, ErrorState, Loading, PageHeader, Pagination, Tabs } from '../components/ui.jsx';
import { fmtDateTime } from '../utils/format.js';

export default function Notifications() {
  const toast = useToast();
  const [page, setPage] = useState(1);
  const [tab, setTab] = useState('all');
  const { data, loading, error, reload } = useAsync(() => api.get('/notifications/', { params: { page, page_size: 20 } }).then((r) => r.data), [page]);

  const rows = data?.results || [];
  const unreadCount = rows.filter((n) => !n.is_read).length;
  const visible = tab === 'unread' ? rows.filter((n) => !n.is_read) : rows;

  return (
    <>
      <PageHeader title="Notification Center" subtitle="Clinical alerts, billing updates, and workflow notifications">
        <button
          type="button"
          className="btn"
          onClick={async () => {
            await api.post('/notifications/read-all/');
            toast.success('All notifications marked as read.');
            reload();
          }}
        >
          <CheckCheck size={15} /> Mark all read
        </button>
      </PageHeader>

      <Tabs
        active={tab}
        onChange={setTab}
        items={[
          { key: 'all', label: 'All Notifications', icon: Bell, count: data?.count },
          { key: 'unread', label: 'Unread on Page', count: unreadCount },
        ]}
      />

      <div className="card table-card">
        {loading && !data ? (
          <Loading label="Loading notifications…" />
        ) : error ? (
          <ErrorState message={error} onRetry={reload} />
        ) : visible.length === 0 ? (
          <EmptyState icon={Bell} title={tab === 'unread' ? 'No unread notifications' : 'No notifications'} hint="You are all caught up." />
        ) : (
          visible.map((n) => (
            <div
              key={n.id}
              className={`notice ${n.is_read ? '' : 'unread'} notice-${n.level}`}
              onClick={async () => {
                if (!n.is_read) {
                  await api.post(`/notifications/${n.id}/read/`);
                  reload();
                }
              }}
            >
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '0.5rem' }}>
                <strong>{n.title}</strong>
                {!n.is_read && <span className="badge badge-info">New</span>}
              </div>
              <span style={{ color: 'var(--text-secondary)', fontSize: '0.86rem' }}>{n.message}</span>
              <small className="muted">{fmtDateTime(n.created_at)}</small>
            </div>
          ))
        )}
        {data && <Pagination page={page} count={data.count} pageSize={20} onPage={setPage} />}
      </div>
    </>
  );
}
