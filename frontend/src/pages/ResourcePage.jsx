import { useEffect, useMemo, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { ArrowDown, ArrowUp, Download, ExternalLink, FileUp, Loader2, Pencil, Plus, RefreshCw, Search, Trash2, X } from 'lucide-react';
import { useAuth } from '../context/AuthContext.jsx';
import { useToast } from '../context/ToastContext.jsx';
import api, { ResourceService, errorMessage, openProtectedPdf } from '../services/api.js';
import {
  Alert,
  Badge,
  ConfirmDialog,
  EmptyState,
  ErrorState,
  Modal,
  PageHeader,
  Pagination,
  TableSkeleton,
} from '../components/ui.jsx';
import ResourceForm from '../components/ResourceForm.jsx';
import ActionDialog from '../components/ActionDialog.jsx';
import { ROW_ACTIONS } from '../modules/actions.js';
import { useDebounced } from '../hooks/useAsync.js';
import { fmtDate, fmtDateTime, money } from '../utils/format.js';

const MONEY = /(amount|price|charge|fee|total|balance|paid|salary|pay|basic|allowances|deductions|cost|subtotal|mrp)/;
const FILE_KINDS = { 'patients/patient-documents': 'patient-document', 'radiology/radiology-images': 'radiology-image' };
const PAGE_SIZE = 20;

async function downloadFile(kind, id, name) {
  const res = await api.get(`/files/${kind}/${id}/`, { responseType: 'blob' });
  const a = document.createElement('a');
  a.href = URL.createObjectURL(res.data);
  a.download = name || 'file';
  document.body.appendChild(a);
  a.click();
  a.remove();
}

function Cell({ field, row, resourceKey }) {
  const v = row[field.name];
  if (field.type === 'reference') return row[`${field.name}_label`] || (v ? `#${v}` : '—');
  if (field.type === 'choice') return <Badge value={v} tone={undefined} />;
  if (field.type === 'boolean') return <Badge value={!!v} />;
  if (field.type === 'date') return fmtDate(v);
  if (field.type === 'datetime') return fmtDateTime(v);
  if (field.type === 'file') {
    return v ? (
      <button type="button" className="link small" onClick={() => downloadFile(FILE_KINDS[resourceKey], row.id, String(v).split('/').pop())}>
        <Download size={14} /> Download
      </button>
    ) : (
      <span className="muted">—</span>
    );
  }
  if (field.type === 'number' && v !== null && v !== '' && MONEY.test(field.name)) {
    return <span className="tabular strong">{money(v)}</span>;
  }
  if (v === null || v === undefined || v === '') return <span className="muted">—</span>;
  return String(v).length > 58 ? `${String(v).slice(0, 58)}…` : String(v);
}

export default function ResourcePage() {
  const { app, route } = useParams();
  const key = `${app}/${route}`;
  const { schema, hasRole } = useAuth();
  const toast = useToast();
  const meta = schema[key];
  const navigate = useNavigate();
  const service = useMemo(() => new ResourceService(key), [key]);

  const [rows, setRows] = useState({ results: [], count: 0 });
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState('');
  const [filters, setFilters] = useState({});
  const [ordering, setOrdering] = useState('');
  const [state, setState] = useState({ loading: true, error: '' });
  const [editing, setEditing] = useState(null);
  const [pendingAction, setPendingAction] = useState(null);
  const [confirmState, setConfirmState] = useState(null);
  const [confirmBusy, setConfirmBusy] = useState(false);
  const [busyKey, setBusyKey] = useState('');
  const [pdfPreview, setPdfPreview] = useState(null); // { blobUrl, filename, apiUrl }
  const [summaryModal, setSummaryModal] = useState(null); // { requestId, form, saving }
  const [uploadModal, setUploadModal] = useState(null); // { title, category, file, saving, error }
  const [notice, setNotice] = useState(null);
  const q = useDebounced(search, 300);

  useEffect(() => {
    setRows({ results: [], count: 0 });
    setPage(1);
    setSearch('');
    setFilters({});
    setOrdering('');
    setEditing(null);
    setPendingAction(null);
    setConfirmState(null);
    setUploadModal(null);
    setNotice(null);
  }, [key]);

  useEffect(() => () => {
    if (pdfPreview?.blobUrl) URL.revokeObjectURL(pdfPreview.blobUrl);
  }, [pdfPreview]);

  const load = () => {
    setState({ loading: true, error: '' });
    return service
      .list({
        page,
        page_size: PAGE_SIZE,
        q: q || undefined,
        ordering: ordering || undefined,
        ...Object.fromEntries(Object.entries(filters).filter(([, v]) => v !== '')),
      })
      .then((d) => {
        setRows(d);
        setState({ loading: false, error: '' });
      })
      .catch((e) => setState({ loading: false, error: errorMessage(e) }));
  };
  useEffect(() => {
    if (meta) load();
  }, [key, page, q, ordering, JSON.stringify(filters), meta]);

  if (!meta) return <ErrorState message="This section is not available for your role." />;

  const isKnowledgeDocs = key === 'ai_assistant/knowledge-documents';
  const defaultNewRow = () => (isKnowledgeDocs ? { category: 'policy', is_active: true } : {});

  const handleKnowledgeUpload = async (e) => {
    e.preventDefault();
    if (!uploadModal?.file) {
      setUploadModal((u) => ({ ...u, error: 'Please select a .pdf, .txt, .md, or .csv file.' }));
      return;
    }
    setUploadModal((u) => ({ ...u, saving: true, error: '' }));
    try {
      const form = new FormData();
      form.append('file', uploadModal.file);
      if (uploadModal.title?.trim()) form.append('title', uploadModal.title.trim());
      form.append('category', uploadModal.category || 'medical');
      const { data } = await api.post('/ai_assistant/knowledge-documents/upload/', form, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      setUploadModal(null);
      toast.success(`Uploaded "${data.document.title}" (${data.chunks_indexed} chunk${data.chunks_indexed === 1 ? '' : 's'} indexed).`);
      load();
    } catch (err) {
      setUploadModal((u) => ({ ...u, saving: false, error: errorMessage(err) }));
    }
  };

  const handleKnowledgeReindex = async () => {
    setBusyKey('reindex-knowledge');
    setNotice(null);
    try {
      const { data } = await api.post('/ai_assistant/knowledge/reindex/');
      toast.success(`Reindexed AI knowledge base (${data.chunks_indexed} active chunks).`);
      load();
    } catch (err) {
      const msg = errorMessage(err);
      setNotice({ tone: 'danger', text: msg });
      toast.error(msg);
    } finally {
      setBusyKey('');
    }
  };

  const columns = meta.fields
    .filter((f) => !['textarea', 'json'].includes(f.type) && !['id', 'updated_at', 'password'].includes(f.name))
    .slice(0, 7);
  const filterFields = meta.fields
    .filter((f) => ((f.type === 'choice' || f.type === 'boolean') && !f.read_only) || (f.type === 'choice' && f.read_only))
    .slice(0, 3);
  const actions = (ROW_ACTIONS[key] || []).filter((a) => !a.roles || hasRole(...a.roles));
  const hasActiveFilters = Boolean(search || Object.values(filters).some(Boolean));

  const openDischargeSummary = async (row) => {
    const actionId = `summary-${row.id}`;
    setBusyKey(actionId);
    setNotice(null);
    try {
      const { data } = await api.get(`/discharge/discharge-requests/${row.id}/summary/`);
      setSummaryModal({
        requestId: row.id,
        patientName: data.patient_name || row.patient_name || row.admission_label,
        admissionNo: data.admission_no || row.admission_no || '',
        saving: false,
        form: {
          final_diagnosis: data.final_diagnosis || '',
          treatment_summary: data.treatment_summary || '',
          medication_summary: data.medication_summary || '',
          discharge_instructions: data.discharge_instructions || '',
          condition_at_discharge: data.condition_at_discharge || 'improved',
          follow_up_date: data.follow_up_date || '',
          follow_up_notes: data.follow_up_notes || '',
        },
      });
    } catch (e) {
      const err = errorMessage(e);
      setNotice({ tone: 'danger', text: err });
      toast.error(err);
    } finally {
      setBusyKey('');
    }
  };

  const saveDischargeSummary = async (e) => {
    e.preventDefault();
    if (!summaryModal) return;
    setSummaryModal((s) => ({ ...s, saving: true }));
    try {
      await api.post(`/discharge/discharge-requests/${summaryModal.requestId}/summary/`, summaryModal.form);
      setSummaryModal(null);
      toast.success('Discharge summary saved. You can now approve or preview the Summary PDF.');
      load();
    } catch (err) {
      const msg = errorMessage(err);
      setSummaryModal((s) => ({ ...s, saving: false }));
      setNotice({ tone: 'danger', text: msg });
      toast.error(msg);
    }
  };

  const runAction = async (action, row, values = {}, skipConfirm = false) => {
    setNotice(null);
    if (action.kind === 'navigate') return navigate(action.to(row));
    if (action.kind === 'discharge_summary') return openDischargeSummary(row);

    const actionId = `${action.label}-${row.id}`;
    if (action.kind === 'pdf') {
      setBusyKey(actionId);
      try {
        const apiUrl = action.url(row);
        const fname = action.filename ? action.filename(row) : 'document.pdf';
        const { blobUrl, filename } = await openProtectedPdf(apiUrl, { returnBlobUrl: true, filename: fname });
        setPdfPreview({ blobUrl, filename, apiUrl });
      } catch (e) {
        const err = e?.message || 'Unable to generate PDF.';
        setNotice({ tone: 'danger', text: err });
        toast.error(err);
      } finally {
        setBusyKey('');
      }
      return;
    }

    if (action.danger && !action.fields && !skipConfirm) {
      setConfirmState({
        title: action.label,
        message: `Are you sure you want to proceed with "${action.label}"? This action cannot be undone.`,
        confirmLabel: action.label,
        danger: true,
        onConfirm: () => runAction(action, row, values, true),
      });
      return;
    }

    const body = action.body ? action.body(row, values) : Object.fromEntries(Object.entries(values).filter(([, v]) => v !== '' && v !== null));
    setBusyKey(actionId);
    try {
      const { data } = await api.post(action.url(row), body);
      setPendingAction(null);
      setConfirmState(null);
      toast.success(`${action.label} completed.`);
      if (action.then) navigate(action.then(data));
      else load();
    } catch (e) {
      if (pendingAction) throw e;
      setConfirmState(null);
      const err = errorMessage(e);
      setNotice({ tone: 'danger', text: err });
      toast.error(err);
    } finally {
      setBusyKey('');
    }
  };

  const onAction = (action, row) => (action.fields ? setPendingAction({ action, row }) : runAction(action, row));
  const sortBy = (name) => setOrdering((o) => (o === name ? `-${name}` : name));

  const remove = (row) => {
    setConfirmState({
      title: 'Delete record',
      message: 'This record will be permanently deleted. Are you sure you want to continue?',
      confirmLabel: 'Delete permanently',
      danger: true,
      onConfirm: async () => {
        setConfirmBusy(true);
        try {
          await service.remove(row.id);
          setConfirmState(null);
          toast.success('Record deleted.');
          load();
        } catch (e) {
          setConfirmState(null);
          const err = errorMessage(e);
          setNotice({ tone: 'danger', text: err });
          toast.error(err);
        } finally {
          setConfirmBusy(false);
        }
      },
    });
  };

  const save = async (body) => {
    if (editing?.id) await service.update(editing.id, body);
    else await service.create(body);
    setEditing(null);
    toast.success(`${meta.title.replace(/s$/, '')} saved.`);
    load();
  };

  const downloadFromPreview = () => {
    if (!pdfPreview) return;
    const a = document.createElement('a');
    a.href = pdfPreview.blobUrl;
    a.download = pdfPreview.filename || 'document.pdf';
    document.body.appendChild(a);
    a.click();
    a.remove();
    toast.success(`Downloading ${pdfPreview.filename}`);
  };

  return (
    <>
      <PageHeader
        title={meta.title}
        subtitle={state.error ? 'Unable to load module records' : `${rows.count.toLocaleString('en-IN')} record${rows.count === 1 ? '' : 's'} in module`}
      >
        <button type="button" className="btn" onClick={load} disabled={state.loading}>
          <RefreshCw size={15} className={state.loading ? 'spin' : ''} /> Refresh
        </button>
        {isKnowledgeDocs && meta.can_write && (
          <>
            <button type="button" className="btn" onClick={handleKnowledgeReindex} disabled={busyKey === 'reindex-knowledge'}>
              <RefreshCw size={15} className={busyKey === 'reindex-knowledge' ? 'spin' : ''} /> Reindex AI
            </button>
            <button type="button" className="btn" onClick={() => setUploadModal({ title: '', category: 'medical', file: null, saving: false, error: '' })}>
              <FileUp size={15} /> Upload File
            </button>
          </>
        )}
        {meta.can_write && (
          <button type="button" className="btn btn-primary" onClick={() => setEditing(defaultNewRow())}>
            <Plus size={16} /> New {meta.title.replace(/s$/, '')}
          </button>
        )}
      </PageHeader>

      {notice && <Alert tone={notice.tone}>{notice.text}</Alert>}

      <div className="card table-card">
        <div className="table-toolbar">
          <div className="table-toolbar-left">
            <div className="input-icon-wrap">
              <Search size={15} />
              <input
                className="search-input"
                placeholder={`Search ${meta.title.toLowerCase()}…`}
                value={search}
                onChange={(e) => {
                  setSearch(e.target.value);
                  setPage(1);
                }}
              />
            </div>
            {filterFields.map((f) => (
              <select
                key={f.name}
                value={filters[f.name] ?? ''}
                onChange={(e) => {
                  setFilters((s) => ({ ...s, [f.name]: e.target.value }));
                  setPage(1);
                }}
                aria-label={f.label}
              >
                <option value="">{f.label}: All</option>
                {f.type === 'boolean'
                  ? [
                      <option key="t" value="true">Yes</option>,
                      <option key="f" value="false">No</option>,
                    ]
                  : f.choices.map((c) => (
                      <option key={c.value} value={c.value}>{c.label}</option>
                    ))}
              </select>
            ))}
            {hasActiveFilters && (
              <button
                type="button"
                className="btn btn-sm btn-ghost"
                onClick={() => {
                  setSearch('');
                  setFilters({});
                  setPage(1);
                }}
              >
                <X size={14} /> Clear
              </button>
            )}
          </div>
          <div className="table-toolbar-right">
            <span className="badge badge-neutral tabular">{rows.count} total</span>
          </div>
        </div>

        {state.loading && rows.results.length === 0 ? (
          <TableSkeleton rows={6} cols={columns.length + 1} />
        ) : state.error ? (
          <ErrorState message={state.error} onRetry={load} />
        ) : rows.results.length === 0 ? (
          <EmptyState
            title="No records found"
            hint={hasActiveFilters ? 'Try clearing the search or filter criteria.' : meta.can_write ? 'Create the first record to get started.' : undefined}
            action={
              meta.can_write && !hasActiveFilters ? (
                <button type="button" className="btn btn-primary btn-sm" onClick={() => setEditing(defaultNewRow())}>
                  <Plus size={14} /> Add record
                </button>
              ) : undefined
            }
          />
        ) : (
          <div className="table-scroll">
            <table className="table">
              <thead>
                <tr>
                  {columns.map((f) => (
                    <th key={f.name} onClick={() => f.type !== 'reference' && sortBy(f.name)} className={f.type === 'reference' ? '' : 'sortable'}>
                      {f.label}
                      {ordering === f.name && <ArrowUp size={12} />}
                      {ordering === `-${f.name}` && <ArrowDown size={12} />}
                    </th>
                  ))}
                  <th className="actions-col">Actions</th>
                </tr>
              </thead>
              <tbody>
                {rows.results.map((row) => (
                  <tr key={row.id}>
                    {columns.map((f) => (
                      <td key={f.name}><Cell field={f} row={row} resourceKey={key} /></td>
                    ))}
                    <td className="actions-col">
                      {actions
                        .filter((a) => !a.when || a.when(row))
                        .map((a) => {
                          const aid = `${a.label}-${row.id}`;
                          const isBusy = busyKey === aid || (a.kind === 'discharge_summary' && busyKey === `summary-${row.id}`);
                          return (
                            <button
                              key={a.label}
                              type="button"
                              disabled={!!busyKey}
                              className={`btn btn-sm ${a.danger ? 'btn-danger-outline' : ''}`}
                              onClick={() => onAction(a, row)}
                            >
                              {isBusy && <Loader2 size={13} className="spin" />}
                              {a.label}
                            </button>
                          );
                        })}
                      {meta.can_write && !['dispenses', 'goods-receipts'].includes(route) && (
                        <button type="button" className="icon-btn" title="Edit" onClick={() => setEditing(row)}>
                          <Pencil size={15} />
                        </button>
                      )}
                      {meta.can_delete && (
                        <button type="button" className="icon-btn danger" title="Delete" onClick={() => remove(row)}>
                          <Trash2 size={15} />
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        <Pagination page={page} count={rows.count} pageSize={PAGE_SIZE} onPage={setPage} />
      </div>

      {editing && (
        <Modal title={`${editing.id ? 'Edit' : 'New'} ${meta.title.replace(/s$/, '')}`} onClose={() => setEditing(null)} wide>
          <ResourceForm fields={meta.fields} initial={editing} onSubmit={save} onCancel={() => setEditing(null)} />
        </Modal>
      )}
      {uploadModal && (
        <Modal
          title="Upload Knowledge Document (.pdf, .txt, .md, .csv)"
          onClose={() => !uploadModal.saving && setUploadModal(null)}
        >
          <form onSubmit={handleKnowledgeUpload} className="form-grid">
            {uploadModal.error && <div className="form-wide"><Alert tone="danger">{uploadModal.error}</Alert></div>}
            <label className="field form-wide">
              <span>Document Title (optional — defaults to filename)</span>
              <input
                value={uploadModal.title}
                onChange={(e) => setUploadModal((u) => ({ ...u, title: e.target.value }))}
                placeholder="e.g. NABH Infection Control SOP"
              />
            </label>
            <label className="field form-wide">
              <span>Category</span>
              <select
                value={uploadModal.category}
                onChange={(e) => setUploadModal((u) => ({ ...u, category: e.target.value }))}
              >
                <option value="policy">Hospital policy</option>
                <option value="sop">SOP / protocol</option>
                <option value="faq">FAQ</option>
                <option value="medical">Medical reference</option>
                <option value="other">Other</option>
              </select>
            </label>
            <label className="field form-wide">
              <span>Select File <b className="req">*</b></span>
              <input
                type="file"
                accept=".pdf,.txt,.md,.csv"
                required
                onChange={(e) => setUploadModal((u) => ({ ...u, file: e.target.files?.[0] || null, error: '' }))}
              />
            </label>
            <div className="form-actions form-wide">
              <button type="button" className="btn" disabled={uploadModal.saving} onClick={() => setUploadModal(null)}>Cancel</button>
              <button type="submit" className="btn btn-primary" disabled={uploadModal.saving}>
                {uploadModal.saving ? 'Uploading & Indexing…' : 'Upload & Index'}
              </button>
            </div>
          </form>
        </Modal>
      )}
      {pendingAction && (
        <ActionDialog
          action={pendingAction.action}
          row={pendingAction.row}
          onClose={() => setPendingAction(null)}
          onRun={(v) => runAction(pendingAction.action, pendingAction.row, v)}
        />
      )}
      {summaryModal && (
        <Modal
          title={`Discharge Summary — ${summaryModal.patientName} (${summaryModal.admissionNo})`}
          onClose={() => !summaryModal.saving && setSummaryModal(null)}
          wide
        >
          <form onSubmit={saveDischargeSummary} className="form-grid">
            <label className="field form-wide">
              <span>Final Diagnosis <b className="req">*</b></span>
              <input
                required
                value={summaryModal.form.final_diagnosis}
                onChange={(e) => setSummaryModal((s) => ({ ...s, form: { ...s.form, final_diagnosis: e.target.value } }))}
                placeholder="e.g. Viral fever / Acute gastritis"
              />
            </label>
            <label className="field form-wide">
              <span>Treatment Summary <b className="req">*</b></span>
              <textarea
                rows={3}
                required
                value={summaryModal.form.treatment_summary}
                onChange={(e) => setSummaryModal((s) => ({ ...s, form: { ...s.form, treatment_summary: e.target.value } }))}
                placeholder="Hospital course, procedures, and clinical response…"
              />
            </label>
            <label className="field form-wide">
              <span>Medication Summary (Discharge Rx Notes)</span>
              <textarea
                rows={2}
                value={summaryModal.form.medication_summary}
                onChange={(e) => setSummaryModal((s) => ({ ...s, form: { ...s.form, medication_summary: e.target.value } }))}
                placeholder="Optional summary of discharge medications…"
              />
            </label>
            <label className="field form-wide">
              <span>Discharge Instructions</span>
              <textarea
                rows={2}
                value={summaryModal.form.discharge_instructions}
                onChange={(e) => setSummaryModal((s) => ({ ...s, form: { ...s.form, discharge_instructions: e.target.value } }))}
                placeholder="Diet, wound care, activity restrictions, red-flag signs…"
              />
            </label>
            <label className="field">
              <span>Condition at Discharge</span>
              <select
                value={summaryModal.form.condition_at_discharge}
                onChange={(e) => setSummaryModal((s) => ({ ...s, form: { ...s.form, condition_at_discharge: e.target.value } }))}
              >
                <option value="recovered">Recovered</option>
                <option value="improved">Improved</option>
                <option value="stable">Stable</option>
                <option value="referred">Referred</option>
                <option value="lama">Left against medical advice</option>
                <option value="deceased">Deceased</option>
              </select>
            </label>
            <label className="field">
              <span>Follow-Up Date</span>
              <input
                type="date"
                value={summaryModal.form.follow_up_date || ''}
                onChange={(e) => setSummaryModal((s) => ({ ...s, form: { ...s.form, follow_up_date: e.target.value } }))}
              />
            </label>
            <label className="field form-wide">
              <span>Follow-Up Recommendations</span>
              <input
                value={summaryModal.form.follow_up_notes}
                onChange={(e) => setSummaryModal((s) => ({ ...s, form: { ...s.form, follow_up_notes: e.target.value } }))}
                placeholder="e.g. Review in OPD after 7 days with repeat CBC"
              />
            </label>
            <div className="form-actions form-wide">
              <button type="button" className="btn" disabled={summaryModal.saving} onClick={() => setSummaryModal(null)}>Cancel</button>
              <button type="submit" className="btn btn-primary" disabled={summaryModal.saving}>
                {summaryModal.saving ? 'Saving…' : 'Save Discharge Summary'}
              </button>
            </div>
          </form>
        </Modal>
      )}
      {pdfPreview && (
        <Modal
          title={`PDF Preview — ${pdfPreview.filename}`}
          onClose={() => setPdfPreview(null)}
          wide
        >
          <div style={{ display: 'grid', gap: '0.85rem' }}>
            <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '0.5rem', flexWrap: 'wrap' }}>
              <a className="btn btn-sm" href={pdfPreview.blobUrl} target="_blank" rel="noopener noreferrer">
                <ExternalLink size={14} /> Open in New Tab
              </a>
              <button type="button" className="btn btn-sm btn-primary" onClick={downloadFromPreview}>
                <Download size={14} /> Download PDF
              </button>
            </div>
            <iframe
              src={pdfPreview.blobUrl}
              title={pdfPreview.filename}
              style={{ width: '100%', height: '68vh', border: '1px solid var(--border)', borderRadius: 10, background: '#fff' }}
            />
          </div>
        </Modal>
      )}
      <ConfirmDialog
        open={!!confirmState}
        title={confirmState?.title || ''}
        message={confirmState?.message || ''}
        confirmLabel={confirmState?.confirmLabel || 'Confirm'}
        danger={confirmState?.danger}
        busy={confirmBusy}
        onConfirm={() => confirmState?.onConfirm?.()}
        onCancel={() => setConfirmState(null)}
      />
    </>
  );
}
