import ResourceForm from './ResourceForm.jsx';
import { Modal } from './ui.jsx';

/** Collects the small inputs a workflow action needs, then runs it. */
export default function ActionDialog({ action, row, onRun, onClose }) {
  const fields = action.fields.map((f) => ({ ...f, read_only: false, required: f.required ?? false }));
  return (
    <Modal title={action.label} onClose={onClose}>
      <ResourceForm fields={fields} onSubmit={(values) => onRun(values)} onCancel={onClose} submitLabel={action.label} />
    </Modal>
  );
}
