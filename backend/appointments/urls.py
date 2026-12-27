from django.urls import path

from core.registry import ResourceRegistry

from . import views
from .workflow_urls import urlpatterns as workflow_urlpatterns

app_name = "appointments"

ResourceRegistry.register("appointments", "appointments", views.AppointmentCollectionAPIView)

urlpatterns = [
    path("appointments/", views.AppointmentCollectionAPIView.as_view(), name="appointments"),
    path("appointments/<int:pk>/", views.AppointmentDetailAPIView.as_view(), name="appointments-detail"),
]
urlpatterns = workflow_urlpatterns + urlpatterns
