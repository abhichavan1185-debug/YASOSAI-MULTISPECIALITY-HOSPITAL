/**
 * VoiceSettings – persisted voice preferences panel.
 * Stored in localStorage (no API key exposed to frontend).
 */
import { useEffect, useState } from 'react';
import { Volume2 } from 'lucide-react';
import { VOICE_LANGUAGES, getBcp47 } from '../hooks/useVoiceAI.js';

const STORAGE_KEY = 'yasosai_ai_voice_prefs';

export function loadVoicePrefs() {
  try {
    return JSON.parse(localStorage.getItem(STORAGE_KEY) || '{}');
  } catch { return {}; }
}

export function saveVoicePrefs(prefs) {
  try { localStorage.setItem(STORAGE_KEY, JSON.stringify(prefs)); } catch { /* ignore */ }
}

export default function VoiceSettings({ prefs, onChange, voices }) {
  const [testing, setTesting] = useState(false);

  const set = (key, val) => onChange({ ...prefs, [key]: val });

  const testVoice = () => {
    if (!('speechSynthesis' in window)) return;
    window.speechSynthesis.cancel();
    const utter = new SpeechSynthesisUtterance('Hello, I am YASOSAI AI, your hospital assistant.');
    utter.lang = getBcp47(prefs.language || 'en');
    utter.rate = prefs.rate || 1.0;
    utter.volume = prefs.volume ?? 1.0;
    const bcp = getBcp47(prefs.language || 'en');
    const pref = voices.find((v) => v.lang === bcp) || voices.find((v) => v.lang.startsWith(bcp.split('-')[0]));
    if (pref) utter.voice = pref;
    utter.onstart = () => setTesting(true);
    utter.onend = () => setTesting(false);
    window.speechSynthesis.speak(utter);
  };

  return (
    <div className="vs-panel">
      <h3 className="vs-title">Voice Settings</h3>

      <div className="vs-row">
        <label className="vs-label">Language</label>
        <select className="vs-select" value={prefs.language || 'en'} onChange={(e) => set('language', e.target.value)}>
          {VOICE_LANGUAGES.map((l) => <option key={l.code} value={l.code}>{l.label}</option>)}
        </select>
      </div>

      <div className="vs-row">
        <label className="vs-label">Speaking Speed</label>
        <div className="vs-range-row">
          <input type="range" min="0.5" max="2" step="0.1" value={prefs.rate || 1} className="vs-range"
            onChange={(e) => set('rate', parseFloat(e.target.value))} />
          <span className="vs-val">{(prefs.rate || 1).toFixed(1)}×</span>
        </div>
      </div>

      <div className="vs-row">
        <label className="vs-label">Volume</label>
        <div className="vs-range-row">
          <input type="range" min="0" max="1" step="0.05" value={prefs.volume ?? 1} className="vs-range"
            onChange={(e) => set('volume', parseFloat(e.target.value))} />
          <span className="vs-val">{Math.round((prefs.volume ?? 1) * 100)}%</span>
        </div>
      </div>

      <div className="vs-row">
        <label className="vs-label">Auto-speak AI replies</label>
        <label className="vs-toggle">
          <input type="checkbox" checked={!!prefs.autoSpeak} onChange={(e) => set('autoSpeak', e.target.checked)} />
          <span className="vs-toggle-track" />
        </label>
      </div>

      <div className="vs-row">
        <label className="vs-label">Hands-free mode</label>
        <label className="vs-toggle">
          <input type="checkbox" checked={!!prefs.handsFree} onChange={(e) => set('handsFree', e.target.checked)} />
          <span className="vs-toggle-track" />
        </label>
      </div>

      {voices.length > 0 && (
        <div className="vs-row">
          <label className="vs-label">Voice</label>
          <select className="vs-select" value={prefs.voiceName || ''} onChange={(e) => set('voiceName', e.target.value)}>
            <option value="">Auto-select best voice</option>
            {voices
              .filter((v) => v.lang.startsWith((prefs.language || 'en')))
              .map((v) => <option key={v.name} value={v.name}>{v.name}</option>)
            }
          </select>
        </div>
      )}

      <button className="vs-test-btn" onClick={testVoice} disabled={testing}>
        <Volume2 size={14} /> {testing ? 'Playing…' : 'Test Voice'}
      </button>

      <p className="vs-note">
        Voice uses your browser's built-in Speech API. Quality depends on installed browser voices (Chrome/Edge have best support). No API key required.
      </p>
    </div>
  );
}
