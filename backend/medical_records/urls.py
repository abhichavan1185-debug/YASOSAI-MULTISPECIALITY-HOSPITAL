from django.urls import path

from core.registry import ResourceRegistry

from . import views
from .workflow_urls import urlpatterns as workflow_urlpatterns

app_name = "medical_records"

ResourceRegistry.register("medical_records", "medical-records", views.MedicalRecordCollectionAPIView)
ResourceRegistry.register("medical_records", "treatment-history", views.TreatmentHistoryCollectionAPIView)

urlpatterns = [
    path("medical-records/", views.MedicalRecordCollectionAPIView.as_view(), name="medical-records"),
    path("medical-records/<int:pk>/", views.MedicalRecordDetailAPIView.as_view(), name="medical-records-detail"),
    path("treatment-history/", views.TreatmentHistoryCollectionAPIView.as_view(), name="treatment-history"),
    path("treatment-history/<int:pk>/", views.TreatmentHistoryDetailAPIView.as_view(), name="treatment-history-detail"),
]
urlpatterns = workflow_urlpatterns + urlpatterns
