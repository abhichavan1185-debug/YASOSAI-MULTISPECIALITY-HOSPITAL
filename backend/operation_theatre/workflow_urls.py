from django.urls import path

from . import workflow_views

urlpatterns = [
    path("surgeries/<int:pk>/action/", workflow_views.SurgeryActionAPIView.as_view(), name="surgery-action"),
]
