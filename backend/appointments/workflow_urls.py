from django.urls import path

from . import workflow_views

urlpatterns = [
    path("slots/", workflow_views.AvailableSlotsAPIView.as_view(), name="slots"),
    path("appointments/<int:pk>/cancel/", workflow_views.AppointmentCancelAPIView.as_view(), name="appointment-cancel"),
    path("appointments/<int:pk>/reschedule/", workflow_views.AppointmentRescheduleAPIView.as_view(), name="appointment-reschedule"),
    path("appointments/<int:pk>/check-in/", workflow_views.AppointmentCheckInAPIView.as_view(), name="appointment-check-in"),
]
