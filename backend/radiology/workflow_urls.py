from django.urls import path

from . import workflow_views

urlpatterns = [
    path("radiology-orders/<int:pk>/finalize-report/", workflow_views.FinalizeReportAPIView.as_view(), name="finalize-report"),
]
