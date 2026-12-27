import { Navigate, Route, Routes, useLocation } from 'react-router-dom';
import { useAuth } from '../context/AuthContext.jsx';
import MainLayout from '../layouts/MainLayout.jsx';
import { ErrorState, Loading } from '../components/ui.jsx';
import Login from '../pages/Login.jsx';
import Dashboard from '../pages/Dashboard.jsx';
import ResourcePage from '../pages/ResourcePage.jsx';
import PatientRecord, { MyRecordRedirect } from '../pages/PatientRecord.jsx';
import BookAppointment from '../pages/BookAppointment.jsx';
import BedBoard from '../pages/BedBoard.jsx';
import WardMaintenance from '../pages/WardMaintenance.jsx';
import WardReports from '../pages/WardReports.jsx';
import OpdQueue from '../pages/OpdQueue.jsx';
import InvoiceDetail from '../pages/InvoiceDetail.jsx';
import BillingDashboard from '../pages/BillingDashboard.jsx';
import PatientBilling from '../pages/PatientBilling.jsx';
import InsuranceClaims from '../pages/InsuranceClaims.jsx';
import RefundApprovals from '../pages/RefundApprovals.jsx';
import BillingReports from '../pages/BillingReports.jsx';
import LabWorkbench from '../pages/LabWorkbench.jsx';
import Prescribe from '../pages/Prescribe.jsx';
import Dispense from '../pages/Dispense.jsx';
import StockControl from '../pages/StockControl.jsx';
import Reports from '../pages/Reports.jsx';
import AIAssistant from '../pages/AIAssistant.jsx';
import Notifications from '../pages/Notifications.jsx';
import Profile from '../pages/Profile.jsx';

function Protected({ roles, children }) {
  const { user, loading, hasRole } = useAuth();
  const loc = useLocation();
  if (loading) return <Loading label="Restoring session…" />;
  if (!user) return <Navigate to="/login" state={{ from: loc }} replace />;
  if (roles && !hasRole(...roles)) return <ErrorState message="You do not have access to this page." />;
  return children;
}

const STAFF = ['hospital_admin', 'doctor', 'nurse', 'receptionist', 'pharmacist', 'lab_technician', 'billing_executive', 'accountant', 'inventory_manager', 'hr_manager'];
const BILLING_ROLES = ['hospital_admin', 'billing_executive', 'accountant', 'receptionist'];
const FINANCE_ROLES = ['hospital_admin', 'billing_executive', 'accountant'];

export default function AppRoutes() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route element={<Protected><MainLayout /></Protected>}>
        <Route index element={<Navigate to="/dashboard" replace />} />
        <Route path="/dashboard" element={<Dashboard />} />
        <Route path="/r/:app/:route" element={<ResourcePage />} />
        <Route path="/patients/:id/record" element={<PatientRecord />} />
        <Route path="/my-record" element={<MyRecordRedirect />} />
        <Route path="/book-appointment" element={<Protected roles={['hospital_admin', 'receptionist', 'doctor', 'patient']}><BookAppointment /></Protected>} />
        <Route path="/bed-board" element={<Protected roles={STAFF}><BedBoard /></Protected>} />
        <Route path="/wards/maintenance" element={<Protected roles={STAFF}><WardMaintenance /></Protected>} />
        <Route path="/wards/reports" element={<Protected roles={STAFF}><WardReports /></Protected>} />
        <Route path="/opd-queue" element={<Protected roles={['hospital_admin', 'receptionist', 'doctor', 'nurse']}><OpdQueue /></Protected>} />
        <Route path="/invoices/:id" element={<InvoiceDetail />} />
        <Route path="/billing-dashboard" element={<Protected roles={BILLING_ROLES}><BillingDashboard /></Protected>} />
        <Route path="/billing/patient" element={<Protected roles={BILLING_ROLES}><PatientBilling /></Protected>} />
        <Route path="/billing/insurance" element={<Protected roles={BILLING_ROLES}><InsuranceClaims /></Protected>} />
        <Route path="/billing/refunds" element={<Protected roles={BILLING_ROLES}><RefundApprovals /></Protected>} />
        <Route path="/billing/reports" element={<Protected roles={FINANCE_ROLES}><BillingReports /></Protected>} />
        <Route path="/lab/:id" element={<LabWorkbench />} />
        <Route path="/prescribe" element={<Protected roles={['hospital_admin', 'doctor']}><Prescribe /></Protected>} />
        <Route path="/dispense" element={<Protected roles={['hospital_admin', 'pharmacist']}><Dispense /></Protected>} />
        <Route path="/stock" element={<Protected roles={['hospital_admin', 'inventory_manager']}><StockControl /></Protected>} />
        <Route path="/reports" element={<Protected roles={STAFF}><Reports /></Protected>} />
        <Route path="/ai" element={<AIAssistant />} />
        <Route path="/notifications" element={<Notifications />} />
        <Route path="/profile" element={<Profile />} />
        <Route path="*" element={<ErrorState message="Page not found." />} />
      </Route>
    </Routes>
  );
}
