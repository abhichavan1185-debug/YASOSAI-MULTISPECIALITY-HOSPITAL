from django.urls import path

from core.registry import ResourceRegistry

from . import views
from .workflow_urls import urlpatterns as workflow_urlpatterns

app_name = "laboratory"

ResourceRegistry.register("laboratory", "lab-tests", views.LabTestCollectionAPIView)
ResourceRegistry.register("laboratory", "lab-test-parameters", views.LabTestParameterCollectionAPIView)
ResourceRegistry.register("laboratory", "lab-orders", views.LabOrderCollectionAPIView)
ResourceRegistry.register("laboratory", "lab-order-items", views.LabOrderItemCollectionAPIView)
ResourceRegistry.register("laboratory", "lab-samples", views.LabSampleCollectionAPIView)
ResourceRegistry.register("laboratory", "lab-results", views.LabResultCollectionAPIView)

urlpatterns = [
    path("lab-tests/", views.LabTestCollectionAPIView.as_view(), name="lab-tests"),
    path("lab-tests/<int:pk>/", views.LabTestDetailAPIView.as_view(), name="lab-tests-detail"),
    path("lab-test-parameters/", views.LabTestParameterCollectionAPIView.as_view(), name="lab-test-parameters"),
    path("lab-test-parameters/<int:pk>/", views.LabTestParameterDetailAPIView.as_view(), name="lab-test-parameters-detail"),
    path("lab-orders/", views.LabOrderCollectionAPIView.as_view(), name="lab-orders"),
    path("lab-orders/<int:pk>/", views.LabOrderDetailAPIView.as_view(), name="lab-orders-detail"),
    path("lab-order-items/", views.LabOrderItemCollectionAPIView.as_view(), name="lab-order-items"),
    path("lab-order-items/<int:pk>/", views.LabOrderItemDetailAPIView.as_view(), name="lab-order-items-detail"),
    path("lab-samples/", views.LabSampleCollectionAPIView.as_view(), name="lab-samples"),
    path("lab-samples/<int:pk>/", views.LabSampleDetailAPIView.as_view(), name="lab-samples-detail"),
    path("lab-results/", views.LabResultCollectionAPIView.as_view(), name="lab-results"),
    path("lab-results/<int:pk>/", views.LabResultDetailAPIView.as_view(), name="lab-results-detail"),
]
urlpatterns = workflow_urlpatterns + urlpatterns
