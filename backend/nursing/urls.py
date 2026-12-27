from django.urls import path

from core.registry import ResourceRegistry

from . import views

app_name = "nursing"

ResourceRegistry.register("nursing", "nursing-assignments", views.NursingAssignmentCollectionAPIView)
ResourceRegistry.register("nursing", "patient-vitals", views.PatientVitalsCollectionAPIView)
ResourceRegistry.register("nursing", "medication-administrations", views.MedicationAdministrationCollectionAPIView)
ResourceRegistry.register("nursing", "nursing-notes", views.NursingNoteCollectionAPIView)
ResourceRegistry.register("nursing", "care-plans", views.CarePlanCollectionAPIView)

urlpatterns = [
    path("nursing-assignments/", views.NursingAssignmentCollectionAPIView.as_view(), name="nursing-assignments"),
    path("nursing-assignments/<int:pk>/", views.NursingAssignmentDetailAPIView.as_view(), name="nursing-assignments-detail"),
    path("patient-vitals/", views.PatientVitalsCollectionAPIView.as_view(), name="patient-vitals"),
    path("patient-vitals/<int:pk>/", views.PatientVitalsDetailAPIView.as_view(), name="patient-vitals-detail"),
    path("medication-administrations/", views.MedicationAdministrationCollectionAPIView.as_view(), name="medication-administrations"),
    path("medication-administrations/<int:pk>/", views.MedicationAdministrationDetailAPIView.as_view(), name="medication-administrations-detail"),
    path("nursing-notes/", views.NursingNoteCollectionAPIView.as_view(), name="nursing-notes"),
    path("nursing-notes/<int:pk>/", views.NursingNoteDetailAPIView.as_view(), name="nursing-notes-detail"),
    path("care-plans/", views.CarePlanCollectionAPIView.as_view(), name="care-plans"),
    path("care-plans/<int:pk>/", views.CarePlanDetailAPIView.as_view(), name="care-plans-detail"),
]
