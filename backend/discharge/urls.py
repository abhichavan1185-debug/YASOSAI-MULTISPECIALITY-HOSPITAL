from django.urls import path

from core.registry import ResourceRegistry

from . import views
from .workflow_urls import urlpatterns as workflow_urlpatterns

app_name = "discharge"

ResourceRegistry.register("discharge", "discharge-requests", views.DischargeRequestCollectionAPIView)
ResourceRegistry.register("discharge", "discharge-summaries", views.DischargeSummaryCollectionAPIView)

urlpatterns = [
    path("discharge-requests/", views.DischargeRequestCollectionAPIView.as_view(), name="discharge-requests"),
    path("discharge-requests/<int:pk>/", views.DischargeRequestDetailAPIView.as_view(), name="discharge-requests-detail"),
    path("discharge-summaries/", views.DischargeSummaryCollectionAPIView.as_view(), name="discharge-summaries"),
    path("discharge-summaries/<int:pk>/", views.DischargeSummaryDetailAPIView.as_view(), name="discharge-summaries-detail"),
]
urlpatterns = workflow_urlpatterns + urlpatterns
