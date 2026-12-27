from django.urls import path

from core.registry import ResourceRegistry

from . import views
from .workflow_urls import urlpatterns as workflow_urlpatterns

app_name = "emergency"

ResourceRegistry.register("emergency", "emergency-cases", views.EmergencyCaseCollectionAPIView)
ResourceRegistry.register("emergency", "triage-assessments", views.TriageAssessmentCollectionAPIView)
ResourceRegistry.register("emergency", "emergency-treatments", views.EmergencyTreatmentCollectionAPIView)

urlpatterns = [
    path("emergency-cases/", views.EmergencyCaseCollectionAPIView.as_view(), name="emergency-cases"),
    path("emergency-cases/<int:pk>/", views.EmergencyCaseDetailAPIView.as_view(), name="emergency-cases-detail"),
    path("triage-assessments/", views.TriageAssessmentCollectionAPIView.as_view(), name="triage-assessments"),
    path("triage-assessments/<int:pk>/", views.TriageAssessmentDetailAPIView.as_view(), name="triage-assessments-detail"),
    path("emergency-treatments/", views.EmergencyTreatmentCollectionAPIView.as_view(), name="emergency-treatments"),
    path("emergency-treatments/<int:pk>/", views.EmergencyTreatmentDetailAPIView.as_view(), name="emergency-treatments-detail"),
]
urlpatterns = workflow_urlpatterns + urlpatterns
