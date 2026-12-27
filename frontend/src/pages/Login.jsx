import { useState } from 'react';
import { Navigate, useNavigate } from 'react-router-dom';
import { Eye, EyeOff, HeartPulse, Lock, Receipt, ShieldCheck, Sparkles } from 'lucide-react';
import { useAuth } from '../context/AuthContext.jsx';
import { errorMessage } from '../services/api.js';
import { Alert } from '../components/ui.jsx';

export default function Login() {
  const { user, login } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState({ username: '', password: '' });
  const [showPw, setShowPw] = useState(false);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  if (user) return <Navigate to="/dashboard" replace />;

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    setError('');
    try {
      await login(form.username.trim(), form.password);
      navigate('/dashboard');
    } catch (err) {
      setError(err.response?.status === 401 ? 'Incorrect username or password.' : errorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="login-page">
      <section className="login-hero">
        <div className="login-hero-brand">
          <span className="login-hero-mark"><HeartPulse size={24} /></span>
          <div>
            <h1>YASOSAI</h1>
            <span>Multispeciality Hospital · Enterprise HIS</span>
          </div>
        </div>

        <div className="login-hero-copy">
          <h2>Clinical precision, unified hospital operations.</h2>
          <p>
            Manage OPD queues, inpatient beds, diagnostics, pharmacy FEFO dispensing, Indian GST billing, and clinical workflows from one secure workspace.
          </p>

          <div className="login-pillars">
            <div className="login-pillar">
              <ShieldCheck size={20} color="#5eead4" style={{ flexShrink: 0, marginTop: 2 }} />
              <div>
                <strong>Role-Based & Audited Access</strong>
                <small>Granular clinical, nursing, diagnostic, pharmacy, and finance permissions enforced server-side.</small>
              </div>
            </div>
            <div className="login-pillar">
              <Receipt size={20} color="#60a5fa" style={{ flexShrink: 0, marginTop: 2 }} />
              <div>
                <strong>Real-Time Billing & GST Compliance</strong>
                <small>Automated OPD/IPD invoicing, HSN/SAC tax classification, advance adjustments, and PDF receipts.</small>
              </div>
            </div>
            <div className="login-pillar">
              <Sparkles size={20} color="#c084fc" style={{ flexShrink: 0, marginTop: 2 }} />
              <div>
                <strong>Multilingual Voice & Action AI</strong>
                <small>Interactive hospital assistant supporting English, Hindi, Marathi, and Telugu with confirmation controls.</small>
              </div>
            </div>
          </div>
        </div>

        <div className="login-hero-foot">
          <span>YASOSAI Multispeciality Hospital · Nanded, Maharashtra</span>
          <span>Encrypted Session · Audited Activity</span>
        </div>
      </section>

      <section className="login-panel">
        <form className="login-card" onSubmit={submit}>
          <div className="login-mobile-brand">
            <span className="brand-mark"><HeartPulse size={20} /></span>
            <div>
              <strong style={{ letterSpacing: '0.06em' }}>YASOSAI</strong>
              <div className="muted small">Multispeciality Hospital</div>
            </div>
          </div>

          <div className="login-card-head">
            <h2>Sign in to workspace</h2>
            <p>Enter your staff or patient credentials to continue</p>
          </div>

          {error && <Alert tone="danger">{error}</Alert>}

          <div className="field">
            <label htmlFor="login-username"><span>Username</span></label>
            <input
              id="login-username"
              autoFocus
              placeholder="e.g. admin or dev_doctor"
              value={form.username}
              onChange={(e) => setForm({ ...form, username: e.target.value })}
              required
              autoComplete="username"
            />
          </div>

          <div className="field">
            <label htmlFor="login-password"><span>Password</span></label>
            <div style={{ position: 'relative', display: 'flex', alignItems: 'center' }}>
              <input
                id="login-password"
                style={{ width: '100%', paddingRight: '2.5rem' }}
                type={showPw ? 'text' : 'password'}
                placeholder="Enter password"
                value={form.password}
                onChange={(e) => setForm({ ...form, password: e.target.value })}
                required
                autoComplete="current-password"
              />
              <button
                type="button"
                className="icon-btn"
                style={{ position: 'absolute', right: 4, width: 30, height: 30 }}
                onClick={() => setShowPw((s) => !s)}
                aria-label={showPw ? 'Hide password' : 'Show password'}
              >
                {showPw ? <EyeOff size={16} /> : <Eye size={16} />}
              </button>
            </div>
          </div>

          <button className="btn btn-primary btn-lg btn-block" disabled={busy}>
            <Lock size={16} />
            {busy ? 'Signing in…' : 'Sign in'}
          </button>

          <small className="muted" style={{ textAlign: 'center' }}>
            All access is logged and monitored. Unauthorised use is prohibited.
          </small>
        </form>
      </section>
    </div>
  );
}
