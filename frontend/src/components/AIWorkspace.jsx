/**
 * AIWorkspace – Premium full-page AI Assistant.
 * Combines: conversation sidebar, chat panel, voice visualizer,
 * voice settings, and markdown-rendered message bubbles.
 */
import { useCallback, useEffect, useRef, useState } from 'react';
import {
  Bot, FileUp, Globe, Mic, MicOff, Pause, Play, Plus, Send,
  Settings, ShieldCheck, Square, Trash2, Volume2, VolumeX, Zap,
} from 'lucide-react';
import api, { errorMessage } from '../services/api.js';
import useAsync from '../hooks/useAsync.js';
import useVoiceAI, { VOICE_LANGUAGES } from '../hooks/useVoiceAI.js';
import { useAuth } from '../context/AuthContext.jsx';
import { Alert, Badge } from './ui.jsx';
import MessageBubble from './MessageBubble.jsx';
import VoiceVisualizer from './VoiceVisualizer.jsx';
import VoiceSettings, { loadVoicePrefs, saveVoicePrefs } from './VoiceSettings.jsx';
import AIWelcomeScreen from './AIWelcomeScreen.jsx';

export default function AIWorkspace({ compact = false, pageContext = null, contextSuggestions = null }) {
  const { hasRole, user } = useAuth();
  const isAdmin = hasRole('super_admin', 'hospital_admin');

  // ---- voice prefs (persisted) ----
  const [voicePrefs, setVoicePrefs] = useState(() => ({
    language: 'en', rate: 1.0, volume: 1.0, autoSpeak: false, handsFree: false, ...loadVoicePrefs(),
  }));
  const updateVoicePrefs = (p) => { setVoicePrefs(p); saveVoicePrefs(p); };
  const language = voicePrefs.language;

  // ---- conversation state ----
  const status = useAsync(() => api.get('/ai/status/').then((r) => r.data), []);
  const convs = useAsync(() => api.get('/ai/conversations/').then((r) => r.data), []);
  const [active, setActive] = useState(null);
  const [messages, setMessages] = useState([]);
  const [pending, setPending] = useState([]);
  const [text, setText] = useState('');
  const [busy, setBusy] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState('');
  const [info, setInfo] = useState('');
  const [showSettings, setShowSettings] = useState(false);
  const [showSidebar, setShowSidebar] = useState(!compact);
  const [voiceModeUI, setVoiceModeUI] = useState(false); // full-screen voice mode

  const bottom = useRef(null);
  const fileRef = useRef(null);
  const sendRef = useRef(null);
  const inputRef = useRef(null);

  // ---- voice hook ----
  const voice = useVoiceAI({
    language,
    rate: voicePrefs.rate,
    volume: voicePrefs.volume,
    onFinalTranscript: useCallback((transcript) => {
      sendRef.current?.(transcript, true);
    }, []),
  });

  useEffect(() => {
    bottom.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, busy, voice.interim]);

  // ---- open conversation ----
  const openConv = async (id) => {
    setActive(id); setError(''); setInfo('');
    try {
      const { data } = await api.get(`/ai/conversations/${id}/`);
      setMessages(data.messages);
      setPending(data.pending_actions);
      if (data.conversation?.language) updateVoicePrefs({ ...voicePrefs, language: data.conversation.language });
    } catch (e) { setError(errorMessage(e)); }
  };

  const startNew = () => {
    voice.stopSpeaking(); voice.stopListening();
    setActive(null); setMessages([]); setPending([]);
    setError(''); setInfo('');
    setTimeout(() => inputRef.current?.focus(), 100);
  };

  // ---- send message ----
  const send = async (content, fromVoice = false) => {
    const msg = (content ?? text).trim();
    if (!msg || busy) return;
    setText(''); setBusy(true); setError(''); setInfo('');
    setMessages((m) => [...m, { id: `tmp${Date.now()}`, role: 'user', content: msg }]);
    try {
      const { data } = await api.post('/ai/chat/', {
        content: msg,
        conversation: active || undefined,
        language,
        context: pageContext || undefined,
      });
      setActive(data.conversation);
      setMessages((m) => [...m, data.reply]);
      setPending(data.pending_actions || []);
      convs.reload();
      if ((fromVoice || voicePrefs.autoSpeak) && data.reply?.content) {
        voice.speak(data.reply.content);
      }
      // hands-free: restart listening after AI responds
      if (voicePrefs.handsFree && fromVoice) {
        setTimeout(() => voice.startListening(), 600);
      }
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setBusy(false);
    }
  };
  sendRef.current = send;

  // ---- confirm / reject pending action ----
  const decide = async (id, verb) => {
    try {
      const { data } = await api.post(`/ai/actions/${id}/${verb}/`);
      setPending((p) => p.filter((a) => a.id !== id));
      const outcome = verb === 'confirm'
        ? `✅ Done: ${data.summary}${data.result ? ` → ${JSON.stringify(data.result)}` : ''}`
        : `❌ Rejected: ${data.summary}`;
      setMessages((m) => [...m, { id: `act${id}`, role: 'assistant', is_ai_generated: false, content: outcome }]);
      if (voicePrefs.autoSpeak) voice.speak(outcome);
    } catch (e) { setError(errorMessage(e)); }
  };

  const removeConv = async (id) => {
    await api.delete(`/ai/conversations/${id}/`);
    if (active === id) startNew();
    convs.reload();
  };

  // ---- document upload ----
  const handleUpload = async (e) => {
    const file = e.target.files?.[0]; e.target.value = '';
    if (!file) return;
    setUploading(true); setError(''); setInfo('');
    try {
      const form = new FormData();
      form.append('file', file); form.append('category', 'medical');
      const { data } = await api.post('/ai/knowledge-documents/upload/', form, { headers: { 'Content-Type': 'multipart/form-data' } });
      setInfo(`📚 Indexed "${data.document.title}" (${data.chunks_indexed} chunk${data.chunks_indexed !== 1 ? 's' : ''}) into AI Knowledge Base.`);
    } catch (err) { setError(errorMessage(err)); }
    finally { setUploading(false); }
  };

  const liveStatus = voice.listening ? 'listening' : busy ? 'thinking' : voice.speaking ? 'speaking' : 'idle';

  // ---- Full-screen Voice Mode ----
  if (voiceModeUI) {
    return (
      <div className="ai-voice-fullscreen">
        <div className="aivf-header">
          <div className="aivf-brand"><Bot size={22} /> YASOSAI AI Voice</div>
          <div className="aivf-controls">
            <select className="vs-select" value={language}
              onChange={(e) => updateVoicePrefs({ ...voicePrefs, language: e.target.value })}>
              {VOICE_LANGUAGES.map((l) => <option key={l.code} value={l.code}>{l.label}</option>)}
            </select>
            <button className="btn btn-sm" onClick={() => { voice.stopSpeaking(); voice.stopListening(); setVoiceModeUI(false); }}>
              Switch to Text
            </button>
          </div>
        </div>

        <div className="aivf-center">
          <div className={`aivf-orb aivf-orb-${liveStatus}`} aria-label={liveStatus}>
            <Bot size={52} />
          </div>
          <VoiceVisualizer listening={voice.listening} speaking={voice.speaking} busy={busy} micLevel={voice.micLevel} size="lg" />
          <div className="aivf-status-label">
            {voice.listening && <span>🎤 Listening… {voice.interim && <em>"{voice.interim}"</em>}</span>}
            {busy && !voice.listening && <span>⚡ Processing…</span>}
            {voice.speaking && <span>🔊 Speaking…</span>}
            {!voice.listening && !busy && !voice.speaking && <span className="muted">Tap the mic to speak</span>}
          </div>
        </div>

        {/* Last exchange subtitle */}
        {messages.length > 0 && (
          <div className="aivf-subtitles">
            {messages.slice(-2).map((m) => (
              <div key={m.id} className={`aivf-sub ${m.role}`}>
                <strong>{m.role === 'user' ? 'You' : 'AI'}:</strong> {(m.content || '').slice(0, 200)}
              </div>
            ))}
          </div>
        )}

        {pending.map((a) => (
          <div className="aivf-pending" key={a.id}>
            <strong>Confirm: </strong>{a.summary}
            <button className="btn btn-sm btn-primary" onClick={() => decide(a.id, 'confirm')}>Confirm</button>
            <button className="btn btn-sm" onClick={() => decide(a.id, 'reject')}>Reject</button>
          </div>
        ))}

        {(error || voice.voiceError) && (
          <div className="aivf-error">{error || voice.voiceError}</div>
        )}

        <div className="aivf-mic-row">
          {voice.muted
            ? <button className="aivf-mute-btn" onClick={() => voice.setMuted(false)} title="Unmute"><VolumeX size={22} /></button>
            : <button className="aivf-mute-btn" onClick={() => voice.setMuted(true)} title="Mute"><Volume2 size={22} /></button>}

          <button
            className={`aivf-mic-btn ${voice.listening ? 'aivf-mic-active' : ''}`}
            onClick={voice.listening ? voice.stopListening : voice.startListening}
            aria-label={voice.listening ? 'Stop' : 'Speak'}
          >
            {voice.listening ? <MicOff size={32} /> : <Mic size={32} />}
          </button>

          {voice.speaking && (
            <button className="aivf-mute-btn" onClick={voice.stopSpeaking} title="Stop speaking"><Square size={22} /></button>
          )}
          {!voice.speaking && (
            <div style={{ width: 48 }} />
          )}
        </div>
      </div>
    );
  }

  // ---- Normal Chat UI ----
  return (
    <div className={`ai-workspace ${compact ? 'ai-ws-compact' : ''}`}>

      {/* ---- Sidebar ---- */}
      {!compact && showSidebar && (
        <aside className="ai-sidebar">
          <div className="ai-sb-head">
            <div className="ai-sb-brand"><Bot size={18} /> <span>YASOSAI AI</span></div>
            <button className="btn btn-sm btn-primary ai-sb-new" onClick={startNew}><Plus size={14} /> New</button>
          </div>

          {status.data && (
            <div className={`ai-sb-status ${status.data.external_llm ? 'online' : 'fallback'}`}>
              <span className="ai-sb-dot" /> {status.data.external_llm ? `Online · ${status.data.provider}` : 'Built-in fallback'}
            </div>
          )}

          <div className="ai-sb-convlist">
            {(convs.data || []).length === 0 && (
              <p className="muted ai-sb-empty">No conversations yet. Start by typing a question!</p>
            )}
            {(convs.data || []).map((c) => (
              <div key={c.id} className={`ai-sb-conv ${active === c.id ? 'active' : ''}`}>
                <button className="ai-sb-conv-title" onClick={() => openConv(c.id)} title={c.title}>{c.title}</button>
                <button className="icon-btn" onClick={() => removeConv(c.id)} aria-label="Delete conversation"><Trash2 size={13} /></button>
              </div>
            ))}
          </div>

          {isAdmin && (
            <div className="ai-sb-upload">
              <input ref={fileRef} type="file" accept=".txt,.md,.csv,.json,.pdf" hidden onChange={handleUpload} />
              <button className="btn btn-sm btn-block" disabled={uploading} onClick={() => fileRef.current?.click()}>
                <FileUp size={13} /> {uploading ? 'Indexing…' : 'Upload Medical Doc'}
              </button>
            </div>
          )}
        </aside>
      )}

      {/* ---- Main Chat ---- */}
      <div className="ai-main">

        {/* toolbar */}
        <div className="ai-topbar">
          <div className="ai-topbar-left">
            {!compact && (
              <button className="btn btn-sm" onClick={() => setShowSidebar((v) => !v)} title="Toggle history">☰</button>
            )}
            <select
              className="ai-lang-pill"
              value={language}
              onChange={(e) => updateVoicePrefs({ ...voicePrefs, language: e.target.value })}
              aria-label="Language"
            >
              {VOICE_LANGUAGES.map((l) => <option key={l.code} value={l.code}>{l.label}</option>)}
            </select>
            {voice.sttSupported && (
              <button className="btn btn-sm" onClick={() => setVoiceModeUI(true)} title="Full-screen voice mode">
                <Zap size={14} /> Voice Mode
              </button>
            )}
          </div>
          <div className="ai-topbar-right">
            <button className="icon-btn" onClick={() => setShowSettings((v) => !v)} title="Voice settings"><Settings size={16} /></button>
            {compact && <button className="btn btn-sm" onClick={startNew}><Plus size={13} /> New</button>}
          </div>
        </div>

        {showSettings && (
          <div className="ai-settings-drawer">
            <VoiceSettings prefs={voicePrefs} onChange={updateVoicePrefs} voices={voice.voices} />
          </div>
        )}

        {/* status notice */}
        {!compact && status.data && (
          <div className="ai-notice">
            <ShieldCheck size={14} />
            <span>{status.data.notice}</span>
            <strong>{status.data.tools?.length || 0} hospital tools active</strong>
          </div>
        )}

        {/* live voice status bar */}
        {(voice.listening || busy || voice.speaking) && (
          <div className="ai-livebar">
            <VoiceVisualizer listening={voice.listening} speaking={voice.speaking} busy={busy} micLevel={voice.micLevel} size="sm" />
            <span className={`ai-livebar-label ${liveStatus}`}>
              {voice.listening && `Listening (${language.toUpperCase()})…${voice.interim ? ` "${voice.interim}"` : ''}`}
              {busy && !voice.listening && 'AI is thinking & running tools…'}
              {voice.speaking && !voice.listening && 'AI is speaking…'}
            </span>
            {voice.speaking && (
              <>
                <button className="icon-btn" onClick={voice.paused ? voice.resumeSpeaking : voice.pauseSpeaking} title={voice.paused ? 'Resume' : 'Pause'}>
                  {voice.paused ? <Play size={14} /> : <Pause size={14} />}
                </button>
                <button className="icon-btn" onClick={voice.stopSpeaking} title="Stop speaking"><Square size={14} /></button>
              </>
            )}
            <button className="icon-btn" onClick={() => voice.setMuted(!voice.muted)} title={voice.muted ? 'Unmute' : 'Mute'}>
              {voice.muted ? <VolumeX size={14} /> : <Volume2 size={14} />}
            </button>
          </div>
        )}

        {/* messages */}
        <div className="ai-messages-area">
          {messages.length === 0 ? (
            <AIWelcomeScreen onSend={(p) => send(p)} userName={user?.full_name} />
          ) : (
            messages.map((m) => (
              <MessageBubble key={m.id} msg={m} onSpeak={voice.ttsSupported ? voice.speak : null} />
            ))
          )}
          {busy && (
            <div className="msg-row msg-ai">
              <div className="msg-avatar"><Bot size={15} /></div>
              <div className="msg-bubble msg-thinking">
                <span /><span /><span />
              </div>
            </div>
          )}
          <div ref={bottom} />
        </div>

        {/* pending actions */}
        {pending.map((a) => (
          <div className="ai-pending-card" key={a.id}>
            <div className="ai-pending-info">
              <Badge value="pending" />
              <strong>Confirmation Required:</strong> {a.summary}
            </div>
            <div className="ai-pending-btns">
              <button className="btn btn-sm btn-primary" onClick={() => decide(a.id, 'confirm')}>✅ Confirm</button>
              <button className="btn btn-sm" onClick={() => decide(a.id, 'reject')}>Reject</button>
            </div>
          </div>
        ))}

        {info && <div className="ai-info-bar">{info}</div>}
        {(error || voice.voiceError) && (
          <Alert tone="danger">{error || voice.voiceError}</Alert>
        )}

        {/* input area */}
        <form className="ai-inputbar" onSubmit={(e) => { e.preventDefault(); send(); }}>
          <button
            type="button"
            className={`ai-mic-btn ${voice.listening ? 'active' : ''}`}
            onClick={voice.listening ? voice.stopListening : voice.startListening}
            title={voice.listening ? 'Stop recording' : `Speak in ${VOICE_LANGUAGES.find((l) => l.code === language)?.label || 'English'}`}
            aria-label={voice.listening ? 'Stop voice input' : 'Start voice input'}
          >
            {voice.listening ? <MicOff size={18} /> : <Mic size={18} />}
          </button>
          <div className="ai-input-wrap">
            <input
              ref={inputRef}
              className="ai-input-field"
              value={text}
              onChange={(e) => setText(e.target.value)}
              placeholder={voice.listening ? '🎤 Listening…' : 'Type or speak in English, Hindi, Marathi, Telugu…'}
              maxLength={2000}
              aria-label="Message to AI"
              onKeyDown={(e) => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); send(); } }}
            />
            {text && (
              <button type="button" className="ai-input-clear" onClick={() => setText('')} aria-label="Clear">×</button>
            )}
          </div>
          <button className="ai-send-btn" type="submit" disabled={busy || !text.trim()} aria-label="Send message">
            <Send size={18} />
          </button>
        </form>
      </div>
    </div>
  );
}
