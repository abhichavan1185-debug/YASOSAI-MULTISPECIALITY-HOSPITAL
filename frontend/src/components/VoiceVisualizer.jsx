/**
 * VoiceVisualizer – real animated waveform responding to micLevel / speaking state.
 * Uses CSS animations + JS-driven bar heights. No canvas dependency.
 */
import { useEffect, useRef } from 'react';

export default function VoiceVisualizer({ listening, speaking, busy, micLevel = 0, size = 'md' }) {
  const barsRef = useRef([]);
  const rafRef = useRef(null);

  useEffect(() => {
    const bars = barsRef.current;
    if (!bars.length) return;

    const animate = () => {
      bars.forEach((bar, i) => {
        if (!bar) return;
        let h;
        if (listening) {
          // Mic level drives center bars, edges taper
          const center = Math.abs(i - (bars.length - 1) / 2);
          const taper = 1 - center / (bars.length / 2);
          const jitter = (Math.random() - 0.5) * 15;
          h = Math.max(8, (micLevel || 10) * taper + jitter);
        } else if (speaking) {
          // Smooth wave
          const wave = Math.sin(Date.now() / 200 + i * 0.7) * 20 + 30;
          h = Math.max(8, wave);
        } else if (busy) {
          // Pulse
          const pulse = Math.abs(Math.sin(Date.now() / 400 + i * 0.4)) * 25 + 8;
          h = pulse;
        } else {
          h = 6;
        }
        bar.style.height = `${Math.round(h)}px`;
      });
      rafRef.current = requestAnimationFrame(animate);
    };

    animate();
    return () => { if (rafRef.current) cancelAnimationFrame(rafRef.current); };
  }, [listening, speaking, busy, micLevel]);

  const count = size === 'lg' ? 32 : size === 'sm' ? 12 : 20;
  const height = size === 'lg' ? 80 : size === 'sm' ? 36 : 52;

  let color = 'var(--ai-bar-idle, #475569)';
  if (listening) color = 'var(--ai-bar-listen, #ef4444)';
  else if (busy) color = 'var(--ai-bar-think, #3b82f6)';
  else if (speaking) color = 'var(--ai-bar-speak, #10b981)';

  return (
    <div
      className="voice-viz"
      style={{ height: `${height}px`, '--bar-color': color }}
      aria-hidden="true"
    >
      {Array.from({ length: count }, (_, i) => (
        <span
          key={i}
          ref={(el) => { barsRef.current[i] = el; }}
          className="viz-bar"
          style={{ height: '6px', background: color }}
        />
      ))}
    </div>
  );
}
