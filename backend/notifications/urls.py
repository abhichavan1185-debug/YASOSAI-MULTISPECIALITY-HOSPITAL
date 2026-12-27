from django.urls import path

from . import views

app_name = "notifications"

urlpatterns = [
    path("", views.NotificationListAPIView.as_view(), name="list"),
    path("<int:pk>/read/", views.NotificationReadAPIView.as_view(), name="read"),
    path("read-all/", views.NotificationReadAllAPIView.as_view(), name="read-all"),
]
