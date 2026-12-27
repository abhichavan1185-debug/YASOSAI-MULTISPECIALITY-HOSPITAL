/**
 * AIWelcomeScreen – Premium animated welcome shown when no messages exist.
 */
import { Activity, Bot, Calendar, FileText, FlaskConical, HelpCircle, IndianRupee, Package, Stethoscope, Users } from 'lucide-react';

const CARDS = [
  { icon: Calendar, title: 'Book an Appointment', prompt: 'Book an appointment tomorrow with a cardiologist', color: '#3b82f6' },
  { icon: Users, title: 'Register a Patient', prompt: 'I want to register a new patient', color: '#8b5cf6' },
  { icon: FileText, title: 'Explain a Medical Report', prompt: 'Explain what CBC, LFT and KFT blood tests mean', color: '#06b6d4' },
  { icon: Package, title: 'Check Pharmacy Stock', prompt: 'Show medicines that are running low in stock', color: '#f59e0b' },
  { icon: IndianRupee, title: "Today's Revenue Report", prompt: "Generate today's hospital revenue report", color: '#10b981' },
  { icon: Stethoscope, title: 'Medical Questions', prompt: 'What is diabetes? Explain causes, symptoms and treatment', color: '#ef4444' },
  { icon: Activity, title: 'Hospital Operations', prompt: 'Give me a full hospital operational snapshot', color: '#6366f1' },
  { icon: FlaskConical, title: 'Lab Reports', prompt: 'How many laboratory reports are pending today?', color: '#14b8a6' },
  { icon: HelpCircle, title: 'Ask Anything', prompt: 'What can you help me with?', color: '#64748b' },
];

export default function AIWelcomeScreen({ onSend, userName }) {
  return (
    <div className="ai-welcome">
      <div className="ai-welcome-hero">
        <div className="ai-welcome-orb" aria-hidden="true">
          <Bot size={40} />
        </div>
        <h1 className="ai-welcome-heading">Hello{userName ? `, ${userName.split(' ')[0]}` : ''}! I'm YASOSAI AI.</h1>
        <p className="ai-welcome-sub">
          Your intelligent healthcare & hospital operations assistant.
          <br />
          <span className="ai-welcome-hint">Type, speak, or tap a card below to get started.</span>
        </p>
      </div>
      <div className="ai-welcome-grid">
        {CARDS.map((c) => {
          const Icon = c.icon;
          return (
            <button
              key={c.title}
              className="ai-card"
              onClick={() => onSend(c.prompt)}
              style={{ '--card-color': c.color }}
            >
              <div className="ai-card-icon" style={{ background: `${c.color}22`, color: c.color }}>
                <Icon size={20} />
              </div>
              <div className="ai-card-title">{c.title}</div>
              <div className="ai-card-prompt">{c.prompt.slice(0, 55)}…</div>
            </button>
          );
        })}
      </div>
    </div>
  );
}
