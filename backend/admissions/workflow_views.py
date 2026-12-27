from django.http import Http404
from rest_framework import serializers
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.roles import Role
from core.audit import AuditService
from core.permissions import RoleAccessPermission
from wards.models import Bed, Ward

from .models import Admission
from .serializers import AdmissionSerializer
from .services import AdmissionService


class AdmissionTransferAPIView(APIView):
    permission_classes = [IsAuthenticated, RoleAccessPermission]
    write_roles = Role.ADMINS + (Role.DOCTOR, Role.NURSE, Role.RECEPTIONIST)

    def post(self, request, pk):
        try:
            admission = Admission.objects.select_related("bed").get(pk=pk)
        except Admission.DoesNotExist:
            raise Http404
        try:
            new_bed = Bed.objects.get(pk=request.data.get("bed"))
        except (Bed.DoesNotExist, ValueError, TypeError):
            raise serializers.ValidationError({"bed": "A valid bed is required."})
        admission = AdmissionService.transfer(admission, new_bed, request.data.get("reason", ""), request.user)
        AuditService.log(request, "bed_transfer", "Admission", admission.pk, detail={"bed": new_bed.pk})
        return Response(AdmissionSerializer(admission, context={"request": request}).data)


class AdmissionAssignBedAPIView(APIView):
    """Assigns a first bed to an admission that was created without one."""

    permission_classes = [IsAuthenticated, RoleAccessPermission]
    write_roles = Role.ADMINS + (Role.NURSE, Role.RECEPTIONIST)

    def post(self, request, pk):
        try:
            admission = Admission.objects.get(pk=pk)
        except Admission.DoesNotExist:
            raise Http404
        if admission.bed_id:
            raise serializers.ValidationError("This admission already has a bed; use transfer.")
        try:
            bed = Bed.objects.get(pk=request.data.get("bed"))
        except (Bed.DoesNotExist, ValueError, TypeError):
            raise serializers.ValidationError({"bed": "A valid bed is required."})
        admission = AdmissionService.transfer(admission, bed, "Initial bed assignment", request.user)
        return Response(AdmissionSerializer(admission, context={"request": request}).data)


class BedBoardAPIView(APIView):
    """Ward → bed board with current occupant and occupancy counts (live database data)."""

    permission_classes = [IsAuthenticated, RoleAccessPermission]
    read_roles = Role.STAFF

    def get(self, request):
        from wards.views import _build_bed_board_data
        _, wards = _build_bed_board_data(request.user)
        return Response(wards)
