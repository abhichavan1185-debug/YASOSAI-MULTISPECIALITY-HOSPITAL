from django.urls import path

from core.registry import ResourceRegistry

from . import views

app_name = "accounts"

ResourceRegistry.register("accounts", "users", views.UserCollectionAPIView)
ResourceRegistry.register("accounts", "audit-logs", views.AuditLogCollectionAPIView)

urlpatterns = [
    path("login/", views.LoginAPIView.as_view(), name="login"),
    path("refresh/", views.TokenRefreshAPIView.as_view(), name="refresh"),
    path("logout/", views.LogoutAPIView.as_view(), name="logout"),
    path("me/", views.MeAPIView.as_view(), name="me"),
    path("change-password/", views.ChangePasswordAPIView.as_view(), name="change-password"),
    path("roles/", views.RoleListAPIView.as_view(), name="roles"),
    path("users/", views.UserCollectionAPIView.as_view(), name="users"),
    path("users/<int:pk>/", views.UserDetailAPIView.as_view(), name="user-detail"),
    path("audit-logs/", views.AuditLogCollectionAPIView.as_view(), name="audit-logs"),
]
