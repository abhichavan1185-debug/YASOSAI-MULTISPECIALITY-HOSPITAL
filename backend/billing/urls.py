from django.urls import path

from core.registry import ResourceRegistry
from . import views
from .workflow_urls import urlpatterns as workflow_urlpatterns

app_name = "billing"

ResourceRegistry.register("billing", "service-charges", views.ServiceChargeCollectionAPIView)
ResourceRegistry.register("billing", "invoices", views.InvoiceCollectionAPIView)
ResourceRegistry.register("billing", "invoice-items", views.InvoiceItemCollectionAPIView)
ResourceRegistry.register("billing", "payments", views.PaymentCollectionAPIView)
ResourceRegistry.register("billing", "tax-configurations", views.TaxConfigurationCollectionAPIView)
ResourceRegistry.register("billing", "credit-notes", views.CreditNoteCollectionAPIView)
ResourceRegistry.register("billing", "insurance-companies", views.InsuranceCompanyCollectionAPIView)
ResourceRegistry.register("billing", "insurance-claims", views.InsuranceClaimCollectionAPIView)
ResourceRegistry.register("billing", "refund-requests", views.RefundRequestCollectionAPIView)

urlpatterns = [
    path("hospital-settings/", views.HospitalSettingsAPIView.as_view(), name="hospital-settings"),
    path("tax-configurations/", views.TaxConfigurationCollectionAPIView.as_view(), name="tax-configurations"),
    path("tax-configurations/<int:pk>/", views.TaxConfigurationDetailAPIView.as_view(), name="tax-configurations-detail"),
    path("credit-notes/", views.CreditNoteCollectionAPIView.as_view(), name="credit-notes"),
    path("credit-notes/<int:pk>/", views.CreditNoteDetailAPIView.as_view(), name="credit-notes-detail"),
    path("service-charges/", views.ServiceChargeCollectionAPIView.as_view(), name="service-charges"),
    path("service-charges/<int:pk>/", views.ServiceChargeDetailAPIView.as_view(), name="service-charges-detail"),
    path("invoices/", views.InvoiceCollectionAPIView.as_view(), name="invoices"),
    path("invoices/<int:pk>/", views.InvoiceDetailAPIView.as_view(), name="invoices-detail"),
    path("invoice-items/", views.InvoiceItemCollectionAPIView.as_view(), name="invoice-items"),
    path("invoice-items/<int:pk>/", views.InvoiceItemDetailAPIView.as_view(), name="invoice-items-detail"),
    path("payments/", views.PaymentCollectionAPIView.as_view(), name="payments"),
    path("payments/<int:pk>/", views.PaymentDetailAPIView.as_view(), name="payments-detail"),
    path("insurance-companies/", views.InsuranceCompanyCollectionAPIView.as_view(), name="insurance-companies"),
    path("insurance-companies/<int:pk>/", views.InsuranceCompanyDetailAPIView.as_view(), name="insurance-companies-detail"),
    path("insurance-claims/", views.InsuranceClaimCollectionAPIView.as_view(), name="insurance-claims"),
    path("insurance-claims/<int:pk>/", views.InsuranceClaimDetailAPIView.as_view(), name="insurance-claims-detail"),
    path("refund-requests/", views.RefundRequestCollectionAPIView.as_view(), name="refund-requests"),
    path("refund-requests/<int:pk>/", views.RefundRequestDetailAPIView.as_view(), name="refund-requests-detail"),
]

urlpatterns = workflow_urlpatterns + urlpatterns
