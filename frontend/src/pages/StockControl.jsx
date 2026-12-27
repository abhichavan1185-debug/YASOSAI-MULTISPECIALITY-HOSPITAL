import { useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { AlertTriangle, ArrowLeftRight, Boxes, PackageCheck } from 'lucide-react';
import api, { errorMessage } from '../services/api.js';
import useAsync from '../hooks/useAsync.js';
import { useToast } from '../context/ToastContext.jsx';
import ReferenceField from '../components/ReferenceField.jsx';
import { Alert, Badge, EmptyState, ErrorState, Loading, PageHeader, Tabs } from '../components/ui.jsx';

export default function StockControl() {
  const [params] = useSearchParams();
  const toast = useToast();
  const [tab, setTab] = useState(params.get('po') ? 'receive' : 'move');
  const [msg, setMsg] = useState(null);
  const [form, setForm] = useState({ txn_type: 'in', quantity: 1 });
  const [po, setPo] = useState(params.get('po') || '');
  const [lines, setLines] = useState({});
  const alerts = useAsync(() => api.get('/inventory/alerts/').then((r) => r.data), []);
  const poItems = useAsync(
    () => (po ? api.get('/inventory/purchase-order-items/', { params: { purchase_order: po, page_size: 100 } }).then((r) => r.data.results) : Promise.resolve([])),
    [po]
  );

  const f = (n) => ({ value: form[n] ?? '', onChange: (e) => setForm({ ...form, [n]: e.target.value }) });
  const done = (text) => {
    setMsg({ tone: 'success', text });
    toast.success(text);
    alerts.reload();
  };
  const fail = (e) => setMsg({ tone: 'danger', text: errorMessage(e) });

  const alertCount = (alerts.data?.reorder?.length || 0) + (alerts.data?.expiring?.length || 0);

  return (
    <>
      <PageHeader title="Stock Control" subtitle="Every stock movement and receipt is permanently recorded in the ledger." />
      {msg && <Alert tone={msg.tone}>{msg.text}</Alert>}

      <Tabs
        active={tab}
        onChange={setTab}
        items={[
          { key: 'move', label: 'Stock In / Out', icon: Boxes },
          { key: 'transfer', label: 'Location Transfer', icon: ArrowLeftRight },
          { key: 'receive', label: 'Receive Purchase Order', icon: PackageCheck },
          { key: 'alerts', label: 'Reorder & Expiry Alerts', icon: AlertTriangle, count: alertCount },
        ]}
      />

      {tab === 'move' && (
        <form
          className="card form-grid"
          onSubmit={async (e) => {
            e.preventDefault();
            try {
              await api.post('/inventory/stock/move/', form);
              done('Stock movement recorded.');
            } catch (x) {
              fail(x);
            }
          }}
        >
          <label className="field form-wide">
            <span>Inventory Item <b className="req">*</b></span>
            <ReferenceField related="inventory/inventory-items" value={form.item} onChange={(id) => setForm({ ...form, item: id })} />
          </label>
          <label className="field">
            <span>Movement Type</span>
            <select {...f('txn_type')}>
              <option value="in">Stock in</option>
              <option value="out">Stock out (issue)</option>
              <option value="adjust">Adjustment (+/-)</option>
            </select>
          </label>
          <label className="field">
            <span>Quantity <b className="req">*</b></span>
            <input type="number" required {...f('quantity')} />
          </label>
          <label className="field">
            <span>Reference</span>
            <input {...f('reference')} placeholder="e.g. Req #104" />
          </label>
          <label className="field">
            <span>Remarks</span>
            <input {...f('remarks')} placeholder="Optional notes…" />
          </label>
          <div className="form-actions form-wide">
            <button type="submit" className="btn btn-primary" disabled={!form.item}>Record Movement</button>
          </div>
        </form>
      )}

      {tab === 'transfer' && (
        <form
          className="card form-grid"
          onSubmit={async (e) => {
            e.preventDefault();
            try {
              await api.post('/inventory/stock/transfer/', form);
              done('Transfer recorded.');
            } catch (x) {
              fail(x);
            }
          }}
        >
          <label className="field form-wide">
            <span>Inventory Item <b className="req">*</b></span>
            <ReferenceField related="inventory/inventory-items" value={form.item} onChange={(id) => setForm({ ...form, item: id })} />
          </label>
          <label className="field">
            <span>From Location <b className="req">*</b></span>
            <input required {...f('from_location')} placeholder="e.g. Central Store" />
          </label>
          <label className="field">
            <span>To Location <b className="req">*</b></span>
            <input required {...f('to_location')} placeholder="e.g. ICU Ward Store" />
          </label>
          <label className="field">
            <span>Quantity <b className="req">*</b></span>
            <input type="number" min="1" required {...f('quantity')} />
          </label>
          <div className="form-actions form-wide">
            <button type="submit" className="btn btn-primary" disabled={!form.item}>Record Transfer</button>
          </div>
        </form>
      )}

      {tab === 'receive' && (
        <div className="card">
          <label className="field" style={{ marginBottom: '1rem' }}>
            <span>Purchase Order</span>
            <ReferenceField
              related="inventory/purchase-orders"
              filter={{ status__in: 'ordered,partially_received' }}
              value={po}
              initialLabel={po ? `PO #${po}` : ''}
              onChange={(id) => setPo(id)}
            />
          </label>
          {po &&
            (poItems.loading ? (
              <Loading />
            ) : (poItems.data || []).length === 0 ? (
              <EmptyState title="No lines on this purchase order" />
            ) : (
              <div className="table-scroll">
                <table className="table">
                  <thead>
                    <tr>
                      <th>Item</th>
                      <th>Ordered</th>
                      <th>Received</th>
                      <th>Receive Now</th>
                    </tr>
                  </thead>
                  <tbody>
                    {poItems.data.map((i) => (
                      <tr key={i.id}>
                        <td><strong>{i.item_label}</strong></td>
                        <td className="tabular">{i.quantity}</td>
                        <td className="tabular">{i.received_quantity}</td>
                        <td>
                          <input
                            className="inline-input"
                            type="number"
                            min="0"
                            max={i.quantity - i.received_quantity}
                            value={lines[i.id] ?? ''}
                            onChange={(e) => setLines({ ...lines, [i.id]: e.target.value })}
                          />
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ))}
          <div className="form-actions">
            <button
              type="button"
              className="btn btn-primary"
              disabled={!po}
              onClick={async () => {
                const body = Object.entries(lines)
                  .filter(([, q]) => Number(q) > 0)
                  .map(([po_item, quantity]) => ({ po_item: Number(po_item), quantity: Number(quantity) }));
                try {
                  await api.post(`/inventory/purchase-orders/${po}/receive/`, { lines: body, invoice_reference: form.invoice_reference || '' });
                  done('Goods received and stock updated.');
                  setLines({});
                  poItems.reload();
                } catch (x) {
                  fail(x);
                }
              }}
            >
              Confirm Goods Receipt
            </button>
          </div>
        </div>
      )}

      {tab === 'alerts' &&
        (alerts.loading ? (
          <Loading />
        ) : alerts.error ? (
          <ErrorState message={alerts.error} onRetry={alerts.reload} />
        ) : (
          <div className="grid-2">
            <div className="card">
              <div className="widget-head">
                <h3>Reorder Alerts</h3>
                <Badge value={alerts.data.reorder.length} tone={alerts.data.reorder.length ? 'warning' : 'success'} />
              </div>
              {alerts.data.reorder.length === 0 ? (
                <p className="muted">All items are above reorder levels.</p>
              ) : (
                <ul className="plain">
                  {alerts.data.reorder.map((i) => (
                    <li key={i.id} style={{ display: 'flex', justifyContent: 'space-between', padding: '0.45rem 0.6rem', background: 'var(--warning-bg)', borderRadius: 8 }}>
                      <strong>{i.item}</strong>
                      <span className="small tabular">{i.on_hand} on hand (reorder at {i.reorder_level})</span>
                    </li>
                  ))}
                </ul>
              )}
            </div>
            <div className="card">
              <div className="widget-head">
                <h3>Expiry Alerts</h3>
                <Badge value={alerts.data.expiring.length} tone={alerts.data.expiring.length ? 'danger' : 'success'} />
              </div>
              {alerts.data.expiring.length === 0 ? (
                <p className="muted">No items approaching expiry.</p>
              ) : (
                <ul className="plain">
                  {alerts.data.expiring.map((i) => (
                    <li key={i.id} style={{ display: 'flex', justifyContent: 'space-between', padding: '0.45rem 0.6rem', background: 'var(--danger-bg)', borderRadius: 8 }}>
                      <strong>{i.item}</strong>
                      <span className="small">{i.expired ? 'EXPIRED' : 'Expires'} {i.expiry_date}</span>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </div>
        ))}
    </>
  );
}
