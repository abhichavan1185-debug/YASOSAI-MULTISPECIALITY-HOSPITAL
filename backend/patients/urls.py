from django.urls import path

from core.registry import ResourceRegistry

from . import views

app_name = "patients"

ResourceRegistry.register("patients", "patients", views.PatientCollectionAPIView)
ResourceRegistry.register("patients", "allergies", views.AllergyCollectionAPIView)
ResourceRegistry.register("patients", "emergency-contacts", views.EmergencyContactCollectionAPIView)
ResourceRegistry.register("patients", "medical-history-entries", views.MedicalHistoryEntryCollectionAPIView)
ResourceRegistry.register("patients", "patient-documents", views.PatientDocumentCollectionAPIView)

urlpatterns = [
    path("patients/", views.PatientCollectionAPIView.as_view(), name="patients"),
    path("patients/<int:pk>/", views.PatientDetailAPIView.as_view(), name="patients-detail"),
    path("allergies/", views.AllergyCollectionAPIView.as_view(), name="allergies"),
    path("allergies/<int:pk>/", views.AllergyDetailAPIView.as_view(), name="allergies-detail"),
    path("emergency-contacts/", views.EmergencyContactCollectionAPIView.as_view(), name="emergency-contacts"),
    path("emergency-contacts/<int:pk>/", views.EmergencyContactDetailAPIView.as_view(), name="emergency-contacts-detail"),
    path("medical-history-entries/", views.MedicalHistoryEntryCollectionAPIView.as_view(), name="medical-history-entries"),
    path("medical-history-entries/<int:pk>/", views.MedicalHistoryEntryDetailAPIView.as_view(), name="medical-history-entries-detail"),
    path("patient-documents/", views.PatientDocumentCollectionAPIView.as_view(), name="patient-documents"),
    path("patient-documents/<int:pk>/", views.PatientDocumentDetailAPIView.as_view(), name="patient-documents-detail"),
]
