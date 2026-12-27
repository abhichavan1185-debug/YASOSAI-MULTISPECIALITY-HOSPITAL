from django.urls import path

from . import workflow_views

urlpatterns = [
    path("discharge-requests/initiate/", workflow_views.DischargeInitiateAPIView.as_view(), name="initiate"),
    path("discharge-requests/<int:pk>/summary/", workflow_views.DischargeSummaryUpsertAPIView.as_view(), name="summary-upsert"),
    path("discharge-requests/<int:pk>/approve/", workflow_views.DischargeApproveAPIView.as_view(), name="approve"),
    path("discharge-requests/<int:pk>/clear-billing/", workflow_views.DischargeClearBillingAPIView.as_view(), name="clear-billing"),
    path("discharge-requests/<int:pk>/complete/", workflow_views.DischargeCompleteAPIView.as_view(), name="complete"),
    path("discharge-requests/<int:pk>/finalize/", workflow_views.DischargeFinalizeAPIView.as_view(), name="finalize"),
    path("discharge-requests/<int:pk>/summary-pdf/", workflow_views.DischargeSummaryPDFAPIView.as_view(), name="summary-pdf"),
]
