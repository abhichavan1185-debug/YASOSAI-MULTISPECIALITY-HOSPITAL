from django.http import Http404
from rest_framework import serializers
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.roles import Role
from core.audit import AuditService
from core.permissions import RoleAccessPermission
from medical_records.services import MedicalRecordService
from notifications.services import NotificationService

from .models import RadiologyOrder
from .serializers import RadiologyOrderSerializer


class FinalizeReportAPIView(APIView):
    permission_classes = [IsAuthenticated, RoleAccessPermission]
    write_roles = Role.ADMINS + (Role.LAB_TECHNICIAN, Role.DOCTOR)

    def post(self, request, pk):
        try:
            order = RadiologyOrder.objects.select_related("patient", "study", "doctor__user").get(pk=pk)
        except RadiologyOrder.DoesNotExist:
            raise Http404
        report = getattr(order, "report", None)
        if report is None:
            raise serializers.ValidationError("Write the report before finalising.")
        if report.is_final:
            raise serializers.ValidationError("This report is already final.")
        report.is_final = True
        report.save(update_fields=["is_final", "updated_at"])
        order.status = "reported"
        order.save(update_fields=["status", "updated_at"])
        MedicalRecordService.log(order.patient, "radiology", f"{order.study.name} report", f"Impression: {report.impression}", order.doctor, "radiology", order.pk, request.user)
        if order.doctor and order.doctor.user:
            NotificationService.notify(order.doctor.user, f"Radiology report ready: {order.order_number}", report.impression[:200], "info", "radiology")
        AuditService.log(request, "radiology_finalize", "RadiologyOrder", order.pk)
        return Response(RadiologyOrderSerializer(order, context={"request": request}).data)
