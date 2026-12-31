from django.conf import settings
from django.contrib import admin
from django.http import FileResponse, Http404, JsonResponse
from django.urls import include, path, re_path
from django.views import View

from core.files import SecureFileAPIView
from core.views import ResourceSchemaAPIView


class HealthView(View):
    def get(self, request):
        return JsonResponse({"status": "ok", "service": settings.HOSPITAL_NAME})


class SpaIndexView(View):
    """Serves the compiled React SPA index.html for all-in-one single-origin deployment."""

    def get(self, request, *_args, **_kwargs):
        index_file = settings.FRONTEND_DIST_DIR / "index.html"
        if not index_file.is_file():
            raise Http404("Frontend build not found.")
        return FileResponse(open(index_file, "rb"), content_type="text/html; charset=utf-8")


urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/health/", HealthView.as_view(), name="health"),
    path("api/files/<slug:kind>/<int:pk>/", SecureFileAPIView.as_view(), name="secure-file"),
    path("api/meta/resources/", ResourceSchemaAPIView.as_view(), name="resource-schema"),
    path("api/auth/", include("accounts.urls")),
    path("api/accounts/", include("accounts.urls", namespace="accounts_resource")),
    path("api/departments/", include("departments.urls")),
    path("api/patients/", include("patients.urls")),
    path("api/doctors/", include("doctors.urls")),
    path("api/appointments/", include("appointments.urls")),
    path("api/opd/", include("opd.urls")),
    path("api/admissions/", include("admissions.urls")),
    path("api/wards/", include("wards.urls")),
    path("api/nursing/", include("nursing.urls")),
    path("api/medical_records/", include("medical_records.urls")),
    path("api/laboratory/", include("laboratory.urls")),
    path("api/radiology/", include("radiology.urls")),
    path("api/pharmacy/", include("pharmacy.urls")),
    path("api/inventory/", include("inventory.urls")),
    path("api/billing/", include("billing.urls")),
    path("api/discharge/", include("discharge.urls")),
    path("api/staff/", include("staff.urls")),
    path("api/operation_theatre/", include("operation_theatre.urls")),
    path("api/emergency/", include("emergency.urls")),
    path("api/reports/", include("reports.urls")),
    path("api/ai/", include("ai_assistant.urls")),
    path("api/ai_assistant/", include("ai_assistant.urls", namespace="ai_assistant_resource")),
    path("api/notifications/", include("notifications.urls")),
]

if (settings.FRONTEND_DIST_DIR / "index.html").is_file():
    urlpatterns += [
        re_path(r"^(?!api/|admin/|static/|media/).*$", SpaIndexView.as_view(), name="spa-index"),
    ]
