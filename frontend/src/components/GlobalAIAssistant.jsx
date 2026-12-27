import { useMemo, useState } from 'react';
import { useLocation } from 'react-router-dom';
import { Bot, Sparkles, X } from 'lucide-react';
import AIWorkspace from './AIWorkspace.jsx';

function deriveContext(pathname) {
  const parts = pathname.split('/').filter(Boolean);
  if (pathname.startsWith('/invoices/')) {
    return { context: { module: 'billing', page: pathname, invoice_id: parts[1] },
             suggestions: ['Explain this invoice', 'Show unpaid invoices', "Today's total revenue"] };
  }
  if (pathname.startsWith('/patients/') && parts[1]) {
    return { context: { module: 'patients', page: pathname, patient_pk: parts[1] },
             suggestions: ['Show this patient admission history', 'Book an appointment for this patient', 'Explain medical records'] };
  }
  if (pathname.startsWith('/lab/')) {
    return { context: { module: 'laboratory', page: pathname, lab_order_id: parts[1] },
             suggestions: ['Explain lab report values', 'How many lab reports are pending?'] };
  }
  if (pathname.includes('billing')) {
    return { context: { module: 'billing', page: pathname },
             suggestions: ["Today's revenue", 'Show pending invoices', 'Explain GST billing workflow'] };
  }
  if (pathname.includes('dispense') || pathname.includes('pharmacy') || pathname.includes('stock')) {
    return { context: { module: 'pharmacy', page: pathname },
             suggestions: ['Show low stock medicines', 'Search medicine availability'] };
  }
  if (pathname.includes('bed-board') || pathname.includes('admission')) {
    return { context: { module: 'wards', page: pathname },
             suggestions: ['Which beds are available?', 'How many patients are admitted?'] };
  }
  if (pathname.includes('appointment')) {
    return { context: { module: 'appointments', page: pathname },
             suggestions: ["Today's appointments", 'Book an appointment', 'Which doctors are available?'] };
  }
  if (pathname.includes('opd')) {
    return { context: { module: 'opd', page: pathname },
             suggestions: ['Show OPD queue today', 'Register OPD visit'] };
  }
  return { context: { module: parts[0] || 'dashboard', page: pathname }, suggestions: null };
}

export default function GlobalAIAssistant() {
  const [open, setOpen] = useState(false);
  const { pathname } = useLocation();
  const { context, suggestions } = useMemo(() => deriveContext(pathname), [pathname]);

  if (pathname === '/ai') return null; // already on full page

  return (
    <>
      <button
        type="button"
        className="ai-fab"
        onClick={() => setOpen((v) => !v)}
        aria-label={open ? 'Close AI Agent' : 'Open YASOSAI AI Agent'}
        title="YASOSAI AI Agent – Voice & Text"
      >
        {open ? <X size={20} /> : <Sparkles size={20} />}
        <span className="ai-fab-label">{open ? 'Close' : 'AI Agent'}</span>
      </button>

      {open && (
        <div className="ai-drawer" role="dialog" aria-modal="true" aria-label="YASOSAI AI Agent">
          <div className="ai-drawer-head">
            <div className="ai-drawer-title">
              <Bot size={18} />
              <div>
                <strong>YASOSAI AI Agent</strong>
                <small className="muted">Context: {context.module}</small>
              </div>
            </div>
            <button type="button" className="icon-btn" onClick={() => setOpen(false)} aria-label="Close AI Agent">
              <X size={18} />
            </button>
          </div>
          <div className="ai-drawer-body">
            <AIWorkspace compact pageContext={context} contextSuggestions={suggestions} />
          </div>
        </div>
      )}
    </>
  );
}
