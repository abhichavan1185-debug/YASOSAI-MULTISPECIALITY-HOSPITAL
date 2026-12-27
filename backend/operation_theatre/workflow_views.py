from django.http import Http404
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.roles import Role
from core.audit import AuditService
from core.permissions import RoleAccessPermission

from .models import Surgery
from .serializers import SurgerySerializer
from .services import SurgeryService


class SurgeryActionAPIView(APIView):
    permission_classes = [IsAuthenticated, RoleAccessPermission]
    write_roles = Role.ADMINS + (Role.DOCTOR, Role.NURSE)

    def post(self, request, pk):
        try:
            surgery = Surgery.objects.select_related("ot_room", "patient", "surgeon__user").get(pk=pk)
        except Surgery.DoesNotExist:
            raise Http404
        surgery = SurgeryService.act(surgery, request.data.get("action"), request.user)
        AuditService.log(request, f"surgery_{request.data.get('action')}", "Surgery", surgery.pk)
        return Response(SurgerySerializer(surgery, context={"request": request}).data)
