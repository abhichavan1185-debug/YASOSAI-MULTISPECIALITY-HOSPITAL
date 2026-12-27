from django.urls import path

from core.registry import ResourceRegistry

from . import views
from .workflow_urls import urlpatterns as workflow_urlpatterns

app_name = "radiology"

ResourceRegistry.register("radiology", "radiology-studies", views.RadiologyStudyCollectionAPIView)
ResourceRegistry.register("radiology", "radiology-orders", views.RadiologyOrderCollectionAPIView)
ResourceRegistry.register("radiology", "radiology-reports", views.RadiologyReportCollectionAPIView)
ResourceRegistry.register("radiology", "radiology-images", views.RadiologyImageCollectionAPIView)

urlpatterns = [
    path("radiology-studies/", views.RadiologyStudyCollectionAPIView.as_view(), name="radiology-studies"),
    path("radiology-studies/<int:pk>/", views.RadiologyStudyDetailAPIView.as_view(), name="radiology-studies-detail"),
    path("radiology-orders/", views.RadiologyOrderCollectionAPIView.as_view(), name="radiology-orders"),
    path("radiology-orders/<int:pk>/", views.RadiologyOrderDetailAPIView.as_view(), name="radiology-orders-detail"),
    path("radiology-reports/", views.RadiologyReportCollectionAPIView.as_view(), name="radiology-reports"),
    path("radiology-reports/<int:pk>/", views.RadiologyReportDetailAPIView.as_view(), name="radiology-reports-detail"),
    path("radiology-images/", views.RadiologyImageCollectionAPIView.as_view(), name="radiology-images"),
    path("radiology-images/<int:pk>/", views.RadiologyImageDetailAPIView.as_view(), name="radiology-images-detail"),
]
urlpatterns = workflow_urlpatterns + urlpatterns
