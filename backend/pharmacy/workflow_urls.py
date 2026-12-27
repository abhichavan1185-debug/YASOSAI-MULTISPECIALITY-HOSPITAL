from django.urls import path

from . import workflow_views

urlpatterns = [
    path("prescriptions/issue/", workflow_views.PrescriptionIssueAPIView.as_view(), name="prescription-issue"),
    path("prescriptions/<int:pk>/full/", workflow_views.PrescriptionDetailFullAPIView.as_view(), name="prescription-full"),
    path("dispenses/create/", workflow_views.DispenseCreateAPIView.as_view(), name="dispense-create"),
    path("returns/create/", workflow_views.MedicineReturnCreateAPIView.as_view(), name="return-create"),
    path("stock-alerts/", workflow_views.StockAlertsAPIView.as_view(), name="stock-alerts"),
]
