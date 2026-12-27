from django.urls import path
from . import workflow_views

urlpatterns = [
    path("dashboard/", workflow_views.BillingDashboardAPIView.as_view(), name="billing-dashboard"),
    path("reports/", workflow_views.BillingReportsAPIView.as_view(), name="billing-reports"),
    path("patient-summary/<int:patient_id>/", workflow_views.PatientBillingSummaryAPIView.as_view(), name="patient-billing-summary"),
    path("invoices/generate-opd/", workflow_views.GenerateOPDInvoiceAPIView.as_view(), name="generate-opd"),
    path("invoices/generate-ipd/", workflow_views.GenerateIPDInvoiceAPIView.as_view(), name="generate-ipd"),
    path("invoices/generate-pharmacy/", workflow_views.GeneratePharmacyInvoiceAPIView.as_view(), name="generate-pharmacy"),
    path("invoices/generate-discharge/", workflow_views.GenerateDischargeInvoiceAPIView.as_view(), name="generate-discharge"),
    path("invoices/<int:pk>/add-catalogue-item/", workflow_views.AddCatalogueItemAPIView.as_view(), name="invoice-add-catalogue-item"),
    path("invoices/<int:pk>/issue/", workflow_views.InvoiceIssueAPIView.as_view(), name="invoice-issue"),
    path("invoices/<int:pk>/cancel/", workflow_views.InvoiceCancelAPIView.as_view(), name="invoice-cancel"),
    path("invoices/<int:pk>/apply-advance/", workflow_views.ApplyAdvanceAPIView.as_view(), name="invoice-apply-advance"),
    path("invoices/<int:pk>/credit-note/", workflow_views.IssueCreditNoteAPIView.as_view(), name="invoice-credit-note"),
    path("invoices/<int:pk>/credit-notes/", workflow_views.IssueCreditNoteAPIView.as_view(), name="invoice-credit-notes"),
    path("invoices/<int:pk>/pdf/", workflow_views.InvoicePDFAPIView.as_view(), name="invoice-pdf"),
    path("payments/<int:pk>/verify/", workflow_views.VerifyPaymentAPIView.as_view(), name="payment-verify"),
    path("payments/<int:pk>/receipt/", workflow_views.ReceiptPDFAPIView.as_view(), name="receipt-pdf"),
    path("advance-balance/<int:patient_id>/", workflow_views.AdvanceBalanceAPIView.as_view(), name="advance-balance"),
    path("insurance-claims/<int:pk>/submit/", workflow_views.InsuranceClaimSubmitAPIView.as_view(), name="claim-submit"),
    path("insurance-claims/<int:pk>/review/", workflow_views.InsuranceClaimReviewAPIView.as_view(), name="claim-review"),
    path("insurance-claims/<int:pk>/approve/", workflow_views.InsuranceClaimApproveAPIView.as_view(), name="claim-approve"),
    path("insurance-claims/<int:pk>/reject/", workflow_views.InsuranceClaimRejectAPIView.as_view(), name="claim-reject"),
    path("insurance-claims/<int:pk>/settle/", workflow_views.InsuranceClaimSettleAPIView.as_view(), name="claim-settle"),
    path("refund-requests/<int:pk>/approve/", workflow_views.RefundRequestApproveAPIView.as_view(), name="refund-approve"),
    path("refund-requests/<int:pk>/reject/", workflow_views.RefundRequestRejectAPIView.as_view(), name="refund-reject"),
]
