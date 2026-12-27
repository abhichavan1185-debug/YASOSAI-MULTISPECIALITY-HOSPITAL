from django.urls import path

from . import workflow_views

urlpatterns = [
    path("lab-orders/place/", workflow_views.LabOrderPlaceAPIView.as_view(), name="lab-order-place"),
    path("lab-orders/<int:pk>/collect-sample/", workflow_views.LabOrderCollectSampleAPIView.as_view(), name="lab-order-collect"),
    path("lab-orders/<int:pk>/assign/", workflow_views.LabOrderAssignAPIView.as_view(), name="lab-order-assign"),
    path("lab-orders/<int:pk>/results/", workflow_views.LabOrderResultsAPIView.as_view(), name="lab-order-results"),
    path("lab-orders/<int:pk>/verify/", workflow_views.LabOrderVerifyAPIView.as_view(), name="lab-order-verify"),
    path("lab-orders/<int:pk>/pdf/", workflow_views.LabOrderPDFAPIView.as_view(), name="lab-order-pdf"),
]
