import { useState } from 'react';
import ReferenceField from './ReferenceField.jsx';
import { Alert } from './ui.jsx';
import { errorMessage, fieldErrors } from '../services/api.js';

const inputType = { number: 'number', date: 'date', time: 'time', datetime: 'datetime-local', email: 'email' };

const toInputValue = (type, v) => {
  if (v === null || v === undefined) return '';
  if (type === 'datetime') return String(v).slice(0, 16);
  return v;
};

/** Renders a form from backend schema fields. Works for create and edit. */
export default function ResourceForm({ fields, initial = {}, onSubmit, onCancel, submitLabel = 'Save', hiddenFields = [] }) {
  const editable = fields.filter((f) => !f.read_only && f.name !== 'id' && !hiddenFields.includes(f.name));
  const [values, setValues] = useState(() => Object.fromEntries(editable.map((f) => [f.name, toInputValue(f.type, initial[f.name])])));
  const [labels, setLabels] = useState(() => Object.fromEntries(editable.filter((f) => f.type === 'reference').map((f) => [f.name, initial[`${f.name}_label`]])));
  const [errors, setErrors] = useState({});
  const [formError, setFormError] = useState('');
  const [busy, setBusy] = useState(false);

  const set = (name, v) => setValues((s) => ({ ...s, [name]: v }));

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true); setErrors({}); setFormError('');
    const hasFile = editable.some((f) => f.type === 'file' && values[f.name] instanceof File);
    const body = hasFile ? new FormData() : {};
    for (const f of editable) {
      let v = values[f.name];
      if (f.type === 'file' && !(v instanceof File)) continue;
      if (v === '' || v === undefined) {
        if (f.required || f.type === 'boolean') { v = f.type === 'boolean' ? false : v; } else if (f.type !== 'text' && f.type !== 'textarea' && f.type !== 'choice' && f.type !== 'email') { v = null; }
      }
      if (f.type === 'datetime' && v) v = new Date(v).toISOString();
      if (f.type === 'json' && typeof v === 'string' && v) { try { v = JSON.parse(v); } catch { setErrors({ [f.name]: 'Invalid JSON' }); setBusy(false); return; } }
      if (hasFile) { if (v !== null && v !== undefined) body.append(f.name, v); } else body[f.name] = v;
    }
    try { await onSubmit(body); } catch (err) { setErrors(fieldErrors(err)); setFormError(errorMessage(err)); } finally { setBusy(false); }
  };

  const renderInput = (f) => {
    const v = values[f.name];
    switch (f.type) {
      case 'boolean': return <label className="check"><input type="checkbox" checked={!!v} onChange={(e) => set(f.name, e.target.checked)} /> Yes</label>;
      case 'choice': return (
        <select value={v ?? ''} onChange={(e) => set(f.name, e.target.value)} required={f.required}>
          {!f.required && <option value="">—</option>}
          {f.required && v === '' && <option value="">Select…</option>}
          {f.choices.map((c) => <option key={c.value} value={c.value}>{c.label}</option>)}
        </select>
      );
      case 'reference': return <ReferenceField value={v} initialLabel={labels[f.name]} related={f.related} onChange={(id, label) => { set(f.name, id); setLabels((l) => ({ ...l, [f.name]: label })); }} />;
      case 'textarea': return <textarea rows={3} value={v ?? ''} onChange={(e) => set(f.name, e.target.value)} required={f.required} />;
      case 'json': return <textarea rows={3} value={typeof v === 'object' ? JSON.stringify(v) : v ?? ''} onChange={(e) => set(f.name, e.target.value)} />;
      case 'file': return <input type="file" onChange={(e) => set(f.name, e.target.files[0])} required={f.required && !initial.id} />;
      default: return <input type={f.name.includes('password') ? 'password' : inputType[f.type] || 'text'} step={f.type === 'number' ? 'any' : undefined} value={v ?? ''} onChange={(e) => set(f.name, e.target.value)} required={f.required} autoComplete="off" />;
    }
  };

  return (
    <form onSubmit={submit} className="form-grid">
      {formError && <div className="form-wide"><Alert tone="danger">{formError}</Alert></div>}
      {editable.map((f) => (
        <label key={f.name} className={`field ${['textarea', 'json'].includes(f.type) ? 'form-wide' : ''}`}>
          <span>{f.label}{f.required && <b className="req"> *</b>}</span>
          {renderInput(f)}
          {errors[f.name] && <small className="field-error">{[].concat(errors[f.name]).join(' ')}</small>}
        </label>
      ))}
      <div className="form-actions form-wide">
        {onCancel && <button type="button" className="btn" onClick={onCancel}>Cancel</button>}
        <button className="btn btn-primary" disabled={busy}>{busy ? 'Saving…' : submitLabel}</button>
      </div>
    </form>
  );
}
