from django.urls import path

from core.registry import ResourceRegistry

from . import views

app_name = "departments"

ResourceRegistry.register("departments", "departments", views.DepartmentCollectionAPIView)

urlpatterns = [
    path("departments/", views.DepartmentCollectionAPIView.as_view(), name="departments"),
    path("departments/<int:pk>/", views.DepartmentDetailAPIView.as_view(), name="departments-detail"),
]
