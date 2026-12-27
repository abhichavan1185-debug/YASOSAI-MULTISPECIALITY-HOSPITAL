from django.urls import path

from core.registry import ResourceRegistry

from . import views
from .workflow_urls import urlpatterns as workflow_urlpatterns

app_name = "opd"

ResourceRegistry.register("opd", "opd-visits", views.OPDVisitCollectionAPIView)
ResourceRegistry.register("opd", "opd-vitals", views.OPDVitalsCollectionAPIView)
ResourceRegistry.register("opd", "consultations", views.ConsultationCollectionAPIView)
ResourceRegistry.register("opd", "investigation-requests", views.InvestigationRequestCollectionAPIView)

urlpatterns = [
    path("opd-visits/", views.OPDVisitCollectionAPIView.as_view(), name="opd-visits"),
    path("opd-visits/<int:pk>/", views.OPDVisitDetailAPIView.as_view(), name="opd-visits-detail"),
    path("opd-vitals/", views.OPDVitalsCollectionAPIView.as_view(), name="opd-vitals"),
    path("opd-vitals/<int:pk>/", views.OPDVitalsDetailAPIView.as_view(), name="opd-vitals-detail"),
    path("consultations/", views.ConsultationCollectionAPIView.as_view(), name="consultations"),
    path("consultations/<int:pk>/", views.ConsultationDetailAPIView.as_view(), name="consultations-detail"),
    path("investigation-requests/", views.InvestigationRequestCollectionAPIView.as_view(), name="investigation-requests"),
    path("investigation-requests/<int:pk>/", views.InvestigationRequestDetailAPIView.as_view(), name="investigation-requests-detail"),
]
urlpatterns = workflow_urlpatterns + urlpatterns
