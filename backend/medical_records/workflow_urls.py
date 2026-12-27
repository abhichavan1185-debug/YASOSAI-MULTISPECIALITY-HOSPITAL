from django.urls import path

from . import workflow_views

urlpatterns = [
    path("patient/<int:patient_id>/timeline/", workflow_views.PatientTimelineAPIView.as_view(), name="patient-timeline"),
]
