from django.urls import path

from . import views

app_name = "reports"

urlpatterns = [
    path("dashboard/", views.DashboardAPIView.as_view(), name="dashboard"),
    path("", views.ReportCatalogAPIView.as_view(), name="catalog"),
    path("<slug:name>/", views.ReportAPIView.as_view(), name="report"),
]
