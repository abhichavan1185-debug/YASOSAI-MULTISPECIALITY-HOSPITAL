from datetime import date

from django.http import Http404
from rest_framework import serializers
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.roles import Role
from core.audit import AuditService
from core.permissions import RoleAccessPermission

from .models import OPDVisit
from .serializers import OPDVisitSerializer
from .services import OPDService


class VisitActionAPIView(APIView):
    permission_classes = [IsAuthenticated, RoleAccessPermission]
    write_roles = Role.ADMINS + (Role.DOCTOR, Role.NURSE)
    action_name = ""

    def get_visit(self, pk):
        try:
            return OPDVisit.objects.select_related("patient", "doctor__user", "department", "appointment").get(pk=pk)
        except OPDVisit.DoesNotExist:
            raise Http404

    def run(self, visit, request):
        raise NotImplementedError

    def post(self, request, pk):
        visit = self.run(self.get_visit(pk), request)
        AuditService.log(request, f"opd_{self.action_name}", "OPDVisit", visit.pk)
        return Response(OPDVisitSerializer(visit, context={"request": request}).data)


class VisitStartAPIView(VisitActionAPIView):
    action_name = "start"

    def run(self, visit, request):
        return OPDService.start(visit)


class VisitCompleteAPIView(VisitActionAPIView):
    action_name = "complete"

    def run(self, visit, request):
        return OPDService.complete(visit, request.user)


class OPDQueueAPIView(APIView):
    """Live queue for a doctor (or the whole hospital) for a day, ordered by token."""

    permission_classes = [IsAuthenticated, RoleAccessPermission]
    read_roles = Role.ADMINS + (Role.RECEPTIONIST, Role.DOCTOR, Role.NURSE)

    def get(self, request):
        try:
            day = date.fromisoformat(request.query_params.get("date") or date.today().isoformat())
        except ValueError:
            raise serializers.ValidationError({"date": "Provide a date as YYYY-MM-DD."})
        qs = OPDVisit.objects.filter(visit_date=day).exclude(status="cancelled").select_related("patient", "doctor__user", "department")
        if request.query_params.get("doctor"):
            qs = qs.filter(doctor_id=request.query_params["doctor"])
        elif request.user.role == Role.DOCTOR and hasattr(request.user, "doctor_profile"):
            qs = qs.filter(doctor=request.user.doctor_profile)
        qs = qs.order_by("doctor_id", "token_number")
        return Response({"date": day.isoformat(), "count": qs.count(),
                         "results": OPDVisitSerializer(qs, many=True, context={"request": request}).data})
