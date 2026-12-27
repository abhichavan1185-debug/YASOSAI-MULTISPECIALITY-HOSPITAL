from django.urls import path

from . import workflow_views

urlpatterns = [
    path("emergency-cases/<int:pk>/triage/", workflow_views.TriageAPIView.as_view(), name="triage"),
    path("emergency-cases/<int:pk>/assign-doctor/", workflow_views.AssignDoctorAPIView.as_view(), name="assign-doctor"),
    path("emergency-cases/<int:pk>/allocate-bed/", workflow_views.AllocateBedAPIView.as_view(), name="allocate-bed"),
    path("emergency-cases/<int:pk>/convert-to-admission/", workflow_views.ConvertToAdmissionAPIView.as_view(), name="convert"),
]
