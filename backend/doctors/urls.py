from django.urls import path

from core.registry import ResourceRegistry

from . import views

app_name = "doctors"

ResourceRegistry.register("doctors", "doctors", views.DoctorCollectionAPIView)
ResourceRegistry.register("doctors", "doctor-schedules", views.DoctorScheduleCollectionAPIView)
ResourceRegistry.register("doctors", "doctor-leaves", views.DoctorLeaveCollectionAPIView)

urlpatterns = [
    path("doctors/", views.DoctorCollectionAPIView.as_view(), name="doctors"),
    path("doctors/<int:pk>/", views.DoctorDetailAPIView.as_view(), name="doctors-detail"),
    path("doctor-schedules/", views.DoctorScheduleCollectionAPIView.as_view(), name="doctor-schedules"),
    path("doctor-schedules/<int:pk>/", views.DoctorScheduleDetailAPIView.as_view(), name="doctor-schedules-detail"),
    path("doctor-leaves/", views.DoctorLeaveCollectionAPIView.as_view(), name="doctor-leaves"),
    path("doctor-leaves/<int:pk>/", views.DoctorLeaveDetailAPIView.as_view(), name="doctor-leaves-detail"),
]
