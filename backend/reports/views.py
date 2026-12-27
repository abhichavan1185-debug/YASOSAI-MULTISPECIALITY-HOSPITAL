from rest_framework import serializers
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.roles import Role
from core.audit import AuditService

from .services import DashboardService, ReportService

A = Role.ADMINS
REPORTS = {
    "patients": (ReportService.patients, A + (Role.RECEPTIONIST,)),
    "opd": (ReportService.opd, A + (Role.DOCTOR, Role.RECEPTIONIST)),
    "ipd": (ReportService.ipd, A + (Role.DOCTOR, Role.NURSE)),
    "occupancy": (ReportService.occupancy, A + (Role.NURSE, Role.DOCTOR, Role.RECEPTIONIST)),
    "revenue": (ReportService.revenue, A + Role.FINANCE),
    "outstanding": (ReportService.outstanding, A + Role.FINANCE),
    "doctor-performance": (ReportService.doctor_performance, A),
    "pharmacy": (ReportService.pharmacy, A + (Role.PHARMACIST,)),
    "laboratory": (ReportService.laboratory, A + (Role.LAB_TECHNICIAN, Role.DOCTOR)),
    "inventory": (ReportService.inventory, A + (Role.INVENTORY_MANAGER, Role.PHARMACIST)),
    "departments": (ReportService.departments, A),
}


class DashboardAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        data = DashboardService.build(request.user)
        if request.user.role in Role.ADMINS:
            data["trend"] = DashboardService.trend()
        return Response(data)


class ReportCatalogAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        allowed = request.user.role == Role.SUPER_ADMIN or request.user.is_superuser
        return Response([{"key": k} for k, (_, roles) in REPORTS.items() if allowed or request.user.role in roles])


class ReportAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, name):
        if name not in REPORTS:
            raise serializers.ValidationError({"detail": "Unknown report."})
        fn, roles = REPORTS[name]
        user = request.user
        if not (user.role == Role.SUPER_ADMIN or user.is_superuser or user.role in roles):
            return Response({"detail": "Your role is not permitted to view this report."}, status=403)
        try:
            start, end = ReportService.parse_range(request.query_params)
        except ValueError as exc:
            raise serializers.ValidationError({"detail": str(exc)})
        AuditService.log(request, "report_view", "Report", name)
        data = fn(start, end)
        data["range"] = {"from": start.isoformat(), "to": end.isoformat()}
        return Response(data)
