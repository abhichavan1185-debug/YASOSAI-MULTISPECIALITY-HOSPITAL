import { useEffect, useState } from 'react';
import api from '../services/api.js';
import { useDebounced } from '../hooks/useAsync.js';

/** Type-ahead picker for foreign keys. Searches the related endpoint (`?q=`), shows `_label` values. */
export default function ReferenceField({ value, initialLabel, related, filter, onChange, disabled, placeholder }) {
  const [text, setText] = useState(initialLabel || '');
  const [options, setOptions] = useState([]);
  const [open, setOpen] = useState(false);
  const [loading, setLoading] = useState(false);
  const debounced = useDebounced(text, 250);

  useEffect(() => { if (!value) setText(''); }, [value]);
  useEffect(() => { if (initialLabel) setText(initialLabel); }, [initialLabel]);

  useEffect(() => {
    if (!open || !related) return;
    let live = true;
    setLoading(true);
    api.get(`/${related}/`, { params: { q: debounced || undefined, page_size: 15, ...(filter || {}) } })
      .then((r) => live && setOptions(r.data.results || []))
      .catch(() => live && setOptions([]))
      .finally(() => live && setLoading(false));
    return () => { live = false; };
  }, [debounced, open, related, JSON.stringify(filter)]);

  const pick = (o) => { onChange(o.id, o._label); setText(o._label); setOpen(false); };

  return (
    <div className="ref-field">
      <input
        value={text} disabled={disabled} placeholder={placeholder || 'Type to search…'}
        onFocus={() => setOpen(true)} onBlur={() => setTimeout(() => setOpen(false), 150)}
        onChange={(e) => { setText(e.target.value); setOpen(true); if (value) onChange('', ''); }}
        autoComplete="off"
      />
      {open && (
        <ul className="ref-list">
          {loading && <li className="muted">Searching…</li>}
          {!loading && options.length === 0 && <li className="muted">No matches</li>}
          {options.map((o) => <li key={o.id} onMouseDown={() => pick(o)}>{o._label}</li>)}
        </ul>
      )}
    </div>
  );
}
