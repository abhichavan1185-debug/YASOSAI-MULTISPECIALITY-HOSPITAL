import axios from 'axios';

/** Persists JWTs in localStorage (see docs/ARCHITECTURE.md for the trade-off vs httpOnly cookies). */
export class TokenStore {
  static get access() { return localStorage.getItem('yh_access'); }
  static get refresh() { return localStorage.getItem('yh_refresh'); }
  static set(access, refresh) {
    if (access) localStorage.setItem('yh_access', access);
    if (refresh) localStorage.setItem('yh_refresh', refresh);
  }
  static clear() { localStorage.removeItem('yh_access'); localStorage.removeItem('yh_refresh'); }
}

const baseURL = import.meta.env.VITE_API_URL || '/api';
const api = axios.create({ baseURL });

api.interceptors.request.use((config) => {
  const token = TokenStore.access;
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

let refreshing = null;
api.interceptors.response.use(
  (r) => r,
  async (error) => {
    const original = error.config;
    const isAuthCall = original?.url?.includes('/auth/');
    if (error.response?.status === 401 && !original._retry && TokenStore.refresh && !isAuthCall) {
      original._retry = true;
      refreshing = refreshing || axios.post(`${baseURL}/auth/refresh/`, { refresh: TokenStore.refresh }).finally(() => { refreshing = null; });
      try {
        const { data } = await refreshing;
        TokenStore.set(data.access, data.refresh);
        original.headers.Authorization = `Bearer ${data.access}`;
        return api(original);
      } catch {
        TokenStore.clear();
        window.location.assign('/login');
      }
    }
    throw error;
  }
);

export default api;

/** Thin wrapper over a REST collection, e.g. new ResourceService('patients/patients'). */
export class ResourceService {
  constructor(endpoint) { this.base = `/${endpoint}/`; }
  list(params = {}) { return api.get(this.base, { params }).then((r) => r.data); }
  get(id) { return api.get(`${this.base}${id}/`).then((r) => r.data); }
  create(data) { return api.post(this.base, data, ResourceService.config(data)).then((r) => r.data); }
  update(id, data) { return api.patch(`${this.base}${id}/`, data, ResourceService.config(data)).then((r) => r.data); }
  remove(id) { return api.delete(`${this.base}${id}/`); }
  static config(data) { return data instanceof FormData ? { headers: { 'Content-Type': 'multipart/form-data' } } : {}; }
}

function flattenPayload(data, status) {
  if (!data) return null;
  if (typeof data === 'string') {
    if (data.startsWith('<')) {
      if (status === 404) return 'Requested resource or endpoint was not found (404).';
      if (status === 403) return 'Permission denied (403).';
      if (status === 401) return 'Authentication required (401). Please sign in again.';
      return `Server error (${status || 500}). Please try again later.`;
    }
    return data;
  }
  if (Array.isArray(data)) return data.join(' ');
  if (typeof data === 'object') {
    const parts = [];
    for (const [key, value] of Object.entries(data)) {
      const text = Array.isArray(value) ? value.join(' ') : typeof value === 'object' ? JSON.stringify(value) : String(value);
      parts.push(key === 'detail' || key === 'non_field_errors' ? text : `${key.replace(/_/g, ' ')}: ${text}`);
    }
    if (parts.length) return parts.join(' • ');
  }
  return null;
}

/** Flattens DRF / API errors into readable text with HTTP status & network diagnostics. */
export function errorMessage(err) {
  const status = err?.response?.status;
  const data = err?.response?.data;
  if (!err?.response) {
    return err?.message && !/network error/i.test(err.message)
      ? err.message
      : 'Network error: Unable to connect to the server. Please check your connection and try again.';
  }
  if (data instanceof Blob) {
    return err?.message || `Request failed (${status || 'error'})`;
  }
  const flat = flattenPayload(data, status);
  if (flat) return flat;
  if (status === 401) return 'Authentication required (401). Please sign in again.';
  if (status === 403) return 'Permission denied (403). You are not authorized to access this resource.';
  if (status === 404) return 'Requested resource was not found (404).';
  if (status >= 500) return `Server error (${status}). Please try again later.`;
  return err?.message || 'Something went wrong.';
}

/** Async version that also decodes JSON/text errors wrapped inside Blob responses. */
export async function extractErrorMessage(err) {
  const data = err?.response?.data;
  if (data instanceof Blob) {
    try {
      const text = await data.text();
      try {
        const parsed = JSON.parse(text);
        return flattenPayload(parsed, err?.response?.status) || err?.message || 'Request failed.';
      } catch {
        return flattenPayload(text, err?.response?.status) || err?.message || 'Request failed.';
      }
    } catch {
      return err?.message || 'Unable to read error response.';
    }
  }
  return errorMessage(err);
}

export function fieldErrors(err) {
  const data = err?.response?.data;
  return data && typeof data === 'object' && !(data instanceof Blob) && !Array.isArray(data) ? data : {};
}

function parseFilename(disposition, fallback = 'document.pdf') {
  if (!disposition) return fallback;
  const match = /filename\*?=(?:UTF-8''|"?)([^";\n]+)"?/i.exec(disposition);
  return match?.[1] ? decodeURIComponent(match[1].trim()) : fallback;
}

/**
 * Fetches a protected PDF with the JWT and either:
 * - returns { blobUrl, filename } when returnBlobUrl=true (for preview modals),
 * - triggers a file download when download=true, or
 * - opens in a new browser tab by default.
 */
export async function openProtectedPdf(url, { download = false, filename = 'document.pdf', returnBlobUrl = false } = {}) {
  try {
    const res = await api.get(url, { responseType: 'blob' });
    const ctype = (res.headers?.['content-type'] || res.data?.type || '').toLowerCase();
    if (!ctype.includes('pdf')) {
      const text = await res.data.text();
      let parsedMsg = 'Server did not return a valid PDF document.';
      try {
        parsedMsg = flattenPayload(JSON.parse(text), res.status) || parsedMsg;
      } catch {
        if (text && !text.startsWith('<')) parsedMsg = text;
      }
      throw new Error(parsedMsg);
    }
    const resolvedName = parseFilename(res.headers?.['content-disposition'], filename);
    const pdfBlob = new Blob([res.data], { type: 'application/pdf' });
    const blobUrl = URL.createObjectURL(pdfBlob);

    if (returnBlobUrl) {
      return { blobUrl, filename: resolvedName };
    }

    const a = document.createElement('a');
    a.href = blobUrl;
    if (download) {
      a.download = resolvedName;
    } else {
      a.target = '_blank';
      a.rel = 'noopener';
    }
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(blobUrl), 60000);
    return { blobUrl, filename: resolvedName };
  } catch (err) {
    const msg = await extractErrorMessage(err);
    throw new Error(msg);
  }
}
