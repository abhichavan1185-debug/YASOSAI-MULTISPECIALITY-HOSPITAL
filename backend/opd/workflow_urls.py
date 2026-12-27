from django.urls import path

from . import workflow_views

urlpatterns = [
    path("queue/", workflow_views.OPDQueueAPIView.as_view(), name="queue"),
    path("opd-visits/<int:pk>/start/", workflow_views.VisitStartAPIView.as_view(), name="visit-start"),
    path("opd-visits/<int:pk>/complete/", workflow_views.VisitCompleteAPIView.as_view(), name="visit-complete"),
]
