from django.urls import path

from core.registry import ResourceRegistry

from . import views
from .workflow_urls import urlpatterns as workflow_urlpatterns

app_name = "pharmacy"

ResourceRegistry.register("pharmacy", "medicines", views.MedicineCollectionAPIView)
ResourceRegistry.register("pharmacy", "medicine-batches", views.MedicineBatchCollectionAPIView)
ResourceRegistry.register("pharmacy", "prescriptions", views.PrescriptionCollectionAPIView)
ResourceRegistry.register("pharmacy", "prescription-items", views.PrescriptionItemCollectionAPIView)
ResourceRegistry.register("pharmacy", "dispenses", views.DispenseCollectionAPIView)
ResourceRegistry.register("pharmacy", "dispense-items", views.DispenseItemCollectionAPIView)
ResourceRegistry.register("pharmacy", "medicine-returns", views.MedicineReturnCollectionAPIView)

urlpatterns = [
    path("medicines/", views.MedicineCollectionAPIView.as_view(), name="medicines"),
    path("medicines/<int:pk>/", views.MedicineDetailAPIView.as_view(), name="medicines-detail"),
    path("medicine-batches/", views.MedicineBatchCollectionAPIView.as_view(), name="medicine-batches"),
    path("medicine-batches/<int:pk>/", views.MedicineBatchDetailAPIView.as_view(), name="medicine-batches-detail"),
    path("prescriptions/", views.PrescriptionCollectionAPIView.as_view(), name="prescriptions"),
    path("prescriptions/<int:pk>/", views.PrescriptionDetailAPIView.as_view(), name="prescriptions-detail"),
    path("prescription-items/", views.PrescriptionItemCollectionAPIView.as_view(), name="prescription-items"),
    path("prescription-items/<int:pk>/", views.PrescriptionItemDetailAPIView.as_view(), name="prescription-items-detail"),
    path("dispenses/", views.DispenseCollectionAPIView.as_view(), name="dispenses"),
    path("dispenses/<int:pk>/", views.DispenseDetailAPIView.as_view(), name="dispenses-detail"),
    path("dispense-items/", views.DispenseItemCollectionAPIView.as_view(), name="dispense-items"),
    path("dispense-items/<int:pk>/", views.DispenseItemDetailAPIView.as_view(), name="dispense-items-detail"),
    path("medicine-returns/", views.MedicineReturnCollectionAPIView.as_view(), name="medicine-returns"),
    path("medicine-returns/<int:pk>/", views.MedicineReturnDetailAPIView.as_view(), name="medicine-returns-detail"),
]
urlpatterns = workflow_urlpatterns + urlpatterns
