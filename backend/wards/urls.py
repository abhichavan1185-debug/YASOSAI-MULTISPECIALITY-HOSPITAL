from django.urls import path

from core.registry import ResourceRegistry

from . import views

app_name = "wards"

ResourceRegistry.register("wards", "wards", views.WardCollectionAPIView)
ResourceRegistry.register("wards", "beds", views.BedCollectionAPIView)
ResourceRegistry.register("wards", "maintenance-logs", views.BedMaintenanceLogCollectionAPIView)

urlpatterns = [
    path("overview/", views.WardOverviewAPIView.as_view(), name="wards-overview"),
    path("reports/", views.WardReportsAPIView.as_view(), name="wards-reports"),
    path("setup-60-beds/", views.Setup60BedsAPIView.as_view(), name="setup-60-beds"),
    path("wards/", views.WardCollectionAPIView.as_view(), name="wards"),
    path("wards/<int:pk>/", views.WardDetailAPIView.as_view(), name="wards-detail"),
    path("beds/", views.BedCollectionAPIView.as_view(), name="beds"),
    path("beds/<int:pk>/", views.BedDetailAPIView.as_view(), name="beds-detail"),
    path("beds/<int:pk>/complete-cleaning/", views.BedCompleteCleaningAPIView.as_view(), name="bed-complete-cleaning"),
    path("beds/<int:pk>/mark-maintenance/", views.BedMarkMaintenanceAPIView.as_view(), name="bed-mark-maintenance"),
    path("beds/<int:pk>/complete-maintenance/", views.BedCompleteMaintenanceAPIView.as_view(), name="bed-complete-maintenance"),
    path("beds/<int:pk>/reserve/", views.BedReserveAPIView.as_view(), name="bed-reserve"),
    path("beds/<int:pk>/release-reservation/", views.BedReleaseReservationAPIView.as_view(), name="bed-release-reservation"),
    path("beds/<int:pk>/release-stale/", views.BedReleaseStaleAPIView.as_view(), name="bed-release-stale"),
    path("maintenance-logs/", views.BedMaintenanceLogCollectionAPIView.as_view(), name="maintenance-logs"),
    path("maintenance-logs/<int:pk>/", views.BedMaintenanceLogDetailAPIView.as_view(), name="maintenance-logs-detail"),
]
