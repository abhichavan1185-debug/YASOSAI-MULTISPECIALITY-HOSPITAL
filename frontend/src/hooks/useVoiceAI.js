/**
 * useVoiceAI – Real browser STT (SpeechRecognition) + TTS (SpeechSynthesis).
 * Supports: English (en-IN), Hindi (hi-IN), Marathi (mr-IN), Telugu (te-IN)
 * Also exposes microphone audio-level for the visualizer (via AudioContext / MediaStream).
 */
import { useCallback, useEffect, useRef, useState } from 'react';

export const VOICE_LANGUAGES = [
  { code: 'en', label: 'English', bcp47: 'en-IN' },
  { code: 'hi', label: 'हिन्दी', bcp47: 'hi-IN' },
  { code: 'mr', label: 'मराठी', bcp47: 'mr-IN' },
  { code: 'te', label: 'తెలుగు', bcp47: 'te-IN' },
];

export function getBcp47(code) {
  return VOICE_LANGUAGES.find((l) => l.code === code)?.bcp47 || 'en-IN';
}

// Pick the best quality voice for a language prefix
function pickVoice(voices, bcp47) {
  const lang = bcp47.split('-')[0];
  const PRIORITY = ['Google', 'Microsoft', 'Apple', 'Natural'];
  const matches = voices.filter(
    (v) => v.lang === bcp47 || v.lang.startsWith(lang)
  );
  for (const p of PRIORITY) {
    const found = matches.find((v) => v.name.includes(p));
    if (found) return found;
  }
  return matches[0] || null;
}

// Clean AI markdown for speech (remove *, #, `, ~, URLs, long numbers)
function cleanForSpeech(text) {
  return String(text)
    .replace(/https?:\/\/\S+/g, '')
    .replace(/[*#`_~<>]/g, '')
    .replace(/\n{2,}/g, '. ')
    .replace(/\n/g, ', ')
    .replace(/\s+/g, ' ')
    .trim()
    .slice(0, 2000);
}

export default function useVoiceAI({ language = 'en', rate = 1.0, volume = 1.0, onFinalTranscript } = {}) {
  const [listening, setListening] = useState(false);
  const [speaking, setSpeaking] = useState(false);
  const [paused, setPaused] = useState(false);
  const [muted, setMuted] = useState(false);
  const [interim, setInterim] = useState('');
  const [voiceError, setVoiceError] = useState('');
  const [voices, setVoices] = useState([]);
  const [micLevel, setMicLevel] = useState(0); // 0-100 for visualizer

  const recognitionRef = useRef(null);
  const onFinalRef = useRef(onFinalTranscript);
  onFinalRef.current = onFinalTranscript;

  // AudioContext for microphone level meter
  const audioCtxRef = useRef(null);
  const analyserRef = useRef(null);
  const micStreamRef = useRef(null);
  const micRafRef = useRef(null);

  const sttSupported =
    typeof window !== 'undefined' &&
    !!(window.SpeechRecognition || window.webkitSpeechRecognition);
  const ttsSupported =
    typeof window !== 'undefined' && 'speechSynthesis' in window;

  // Load available voices (async in Chrome)
  useEffect(() => {
    if (!ttsSupported) return;
    const load = () => setVoices(window.speechSynthesis.getVoices() || []);
    load();
    window.speechSynthesis.onvoiceschanged = load;
    return () => { window.speechSynthesis.onvoiceschanged = null; };
  }, [ttsSupported]);

  // ---- Mic Level Meter ----
  const startMicMeter = useCallback(async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      micStreamRef.current = stream;
      const ctx = new (window.AudioContext || window.webkitAudioContext)();
      audioCtxRef.current = ctx;
      const analyser = ctx.createAnalyser();
      analyser.fftSize = 256;
      analyserRef.current = analyser;
      ctx.createMediaStreamSource(stream).connect(analyser);
      const buf = new Uint8Array(analyser.frequencyBinCount);
      const tick = () => {
        analyser.getByteFrequencyData(buf);
        const avg = buf.reduce((a, b) => a + b, 0) / buf.length;
        setMicLevel(Math.min(100, Math.round((avg / 128) * 100)));
        micRafRef.current = requestAnimationFrame(tick);
      };
      tick();
    } catch {
      // permission denied or not supported – silently ignore
    }
  }, []);

  const stopMicMeter = useCallback(() => {
    if (micRafRef.current) cancelAnimationFrame(micRafRef.current);
    micStreamRef.current?.getTracks().forEach((t) => t.stop());
    audioCtxRef.current?.close();
    micRafRef.current = null;
    micStreamRef.current = null;
    audioCtxRef.current = null;
    setMicLevel(0);
  }, []);

  // ---- TTS ----
  const stopSpeaking = useCallback(() => {
    if (!ttsSupported) return;
    window.speechSynthesis.cancel();
    setSpeaking(false);
    setPaused(false);
  }, [ttsSupported]);

  const pauseSpeaking = useCallback(() => {
    if (!ttsSupported) return;
    window.speechSynthesis.pause();
    setPaused(true);
  }, [ttsSupported]);

  const resumeSpeaking = useCallback(() => {
    if (!ttsSupported) return;
    window.speechSynthesis.resume();
    setPaused(false);
  }, [ttsSupported]);

  const speak = useCallback(
    (rawText) => {
      if (!ttsSupported || muted || !rawText) return;
      window.speechSynthesis.cancel(); // stop any previous
      const clean = cleanForSpeech(rawText);
      if (!clean) return;
      const utter = new SpeechSynthesisUtterance(clean);
      const bcp = getBcp47(language);
      utter.lang = bcp;
      utter.rate = Math.max(0.5, Math.min(2, rate));
      utter.volume = Math.max(0, Math.min(1, volume));
      const best = pickVoice(voices, bcp);
      if (best) utter.voice = best;
      utter.onstart = () => { setSpeaking(true); setPaused(false); };
      utter.onend = () => { setSpeaking(false); setPaused(false); };
      utter.onerror = () => { setSpeaking(false); setPaused(false); };
      // Chrome bug: cancel long utterances after 15s, re-speak
      window.speechSynthesis.speak(utter);
    },
    [ttsSupported, muted, language, rate, volume, voices]
  );

  // ---- STT ----
  const stopListening = useCallback(() => {
    try { recognitionRef.current?.stop(); } catch { /* ignore */ }
    setListening(false);
    setInterim('');
    stopMicMeter();
  }, [stopMicMeter]);

  const startListening = useCallback(() => {
    setVoiceError('');
    if (!sttSupported) {
      setVoiceError('Speech recognition requires Chrome or Edge browser.');
      return;
    }
    stopSpeaking(); // allow interruption
    const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
    const rec = new SR();
    rec.lang = getBcp47(language);
    rec.continuous = false;
    rec.interimResults = true;
    rec.maxAlternatives = 3;

    rec.onstart = () => { setListening(true); setInterim(''); startMicMeter(); };
    rec.onresult = (evt) => {
      let interim = '';
      let final = '';
      for (let i = evt.resultIndex; i < evt.results.length; i++) {
        const t = evt.results[i][0].transcript;
        if (evt.results[i].isFinal) final += t;
        else interim += t;
      }
      setInterim(interim);
      if (final.trim() && onFinalRef.current) {
        setInterim('');
        stopMicMeter();
        onFinalRef.current(final.trim());
      }
    };
    rec.onerror = (evt) => {
      setListening(false);
      setInterim('');
      stopMicMeter();
      if (evt.error === 'not-allowed' || evt.error === 'service-not-allowed') {
        setVoiceError('Microphone permission denied. Click the 🔒 icon in your browser address bar and allow microphone.');
      } else if (evt.error === 'no-speech') {
        setVoiceError('No speech detected. Please speak closer to the microphone.');
      } else if (evt.error === 'audio-capture') {
        setVoiceError('No microphone found. Please connect a microphone and try again.');
      } else if (evt.error !== 'aborted') {
        setVoiceError(`Voice error: ${evt.error}. Please try again.`);
      }
    };
    rec.onend = () => { setListening(false); stopMicMeter(); };
    recognitionRef.current = rec;
    try { rec.start(); } catch (e) {
      setListening(false);
      setVoiceError(e?.message || 'Could not start microphone.');
    }
  }, [sttSupported, language, stopSpeaking, startMicMeter, stopMicMeter]);

  // cleanup on unmount
  useEffect(() => {
    return () => {
      try { recognitionRef.current?.abort(); } catch { /* ignore */ }
      if (ttsSupported) window.speechSynthesis.cancel();
      stopMicMeter();
    };
  }, [ttsSupported, stopMicMeter]);

  return {
    sttSupported, ttsSupported,
    listening, speaking, paused, muted, setMuted,
    interim, voiceError, setVoiceError,
    micLevel, voices,
    startListening, stopListening,
    speak, stopSpeaking, pauseSpeaking, resumeSpeaking,
  };
}
