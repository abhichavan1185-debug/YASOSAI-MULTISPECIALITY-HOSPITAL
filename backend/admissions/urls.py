from django.urls import path

from core.registry import ResourceRegistry

from . import views
from .workflow_urls import urlpatterns as workflow_urlpatterns

app_name = "admissions"

ResourceRegistry.register("admissions", "admissions", views.AdmissionCollectionAPIView)
ResourceRegistry.register("admissions", "bed-history", views.BedHistoryCollectionAPIView)

urlpatterns = [
    path("admissions/", views.AdmissionCollectionAPIView.as_view(), name="admissions"),
    path("admissions/<int:pk>/", views.AdmissionDetailAPIView.as_view(), name="admissions-detail"),
    path("bed-history/", views.BedHistoryCollectionAPIView.as_view(), name="bed-history"),
    path("bed-history/<int:pk>/", views.BedHistoryDetailAPIView.as_view(), name="bed-history-detail"),
]
urlpatterns = workflow_urlpatterns + urlpatterns
