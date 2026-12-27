import { useState } from 'react';
import { KeyRound, Save, UserCheck } from 'lucide-react';
import api, { errorMessage } from '../services/api.js';
import { useAuth } from '../context/AuthContext.jsx';
import { useToast } from '../context/ToastContext.jsx';
import { Alert, PageHeader } from '../components/ui.jsx';
import { titleCase } from '../utils/format.js';

export default function Profile() {
  const { user, refresh } = useAuth();
  const toast = useToast();
  const [profile, setProfile] = useState({ first_name: user.first_name, last_name: user.last_name, email: user.email, phone: user.phone });
  const [pw, setPw] = useState({ old_password: '', new_password: '' });
  const [msg, setMsg] = useState(null);

  const run = async (fn, ok, after) => {
    try {
      await fn();
      setMsg({ tone: 'success', text: ok });
      toast.success(ok);
      after?.();
    } catch (e) {
      setMsg({ tone: 'danger', text: errorMessage(e) });
    }
  };

  const initials = String(user.full_name || user.username || 'Y')
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map((s) => s[0])
    .join('')
    .toUpperCase();

  return (
    <>
      <PageHeader title="My Profile & Security" subtitle="Manage your personal contact information and account password" />

      <div className="patient-hero">
        <div className="patient-hero-main">
          <div className="patient-avatar">{initials}</div>
          <div>
            <h2 style={{ margin: 0, fontSize: '1.2rem' }}>{user.full_name}</h2>
            <div className="patient-chips">
              <span className="meta-chip mono">@{user.username}</span>
              <span className="badge badge-info">{titleCase(user.role)}</span>
              {user.email && <span className="meta-chip">{user.email}</span>}
            </div>
          </div>
        </div>
      </div>

      {msg && <Alert tone={msg.tone}>{msg.text}</Alert>}

      <div className="grid-2">
        <form
          className="card form-grid"
          onSubmit={(e) => {
            e.preventDefault();
            run(() => api.patch('/auth/me/', profile), 'Profile updated.', refresh);
          }}
        >
          <div className="widget-head form-wide">
            <h3 style={{ display: 'flex', alignItems: 'center', gap: '0.45rem' }}>
              <UserCheck size={17} color="var(--secondary)" /> Account Details
            </h3>
          </div>
          {['first_name', 'last_name', 'email', 'phone'].map((k) => (
            <label className="field" key={k}>
              <span>{titleCase(k)}</span>
              <input value={profile[k] || ''} onChange={(e) => setProfile({ ...profile, [k]: e.target.value })} />
            </label>
          ))}
          <div className="form-actions form-wide">
            <button type="submit" className="btn btn-primary">
              <Save size={15} /> Save Profile
            </button>
          </div>
        </form>

        <form
          className="card form-grid"
          onSubmit={(e) => {
            e.preventDefault();
            run(() => api.post('/auth/change-password/', pw), 'Password changed.', () => setPw({ old_password: '', new_password: '' }));
          }}
        >
          <div className="widget-head form-wide">
            <h3 style={{ display: 'flex', alignItems: 'center', gap: '0.45rem' }}>
              <KeyRound size={17} color="var(--secondary)" /> Change Password
            </h3>
          </div>
          <label className="field form-wide">
            <span>Current Password</span>
            <input
              type="password"
              value={pw.old_password}
              onChange={(e) => setPw({ ...pw, old_password: e.target.value })}
              required
              autoComplete="current-password"
            />
          </label>
          <label className="field form-wide">
            <span>New Password (minimum 8 characters)</span>
            <input
              type="password"
              value={pw.new_password}
              onChange={(e) => setPw({ ...pw, new_password: e.target.value })}
              required
              autoComplete="new-password"
            />
          </label>
          <div className="form-actions form-wide">
            <button type="submit" className="btn btn-primary">
              <KeyRound size={15} /> Update Password
            </button>
          </div>
        </form>
      </div>
    </>
  );
}
