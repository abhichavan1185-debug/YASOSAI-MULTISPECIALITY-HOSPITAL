from django.http import Http404
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.roles import Role
from core.audit import AuditService
from core.permissions import RoleAccessPermission
from patients.models import Allergy, MedicalHistoryEntry, Patient

from .services import TimelineService


class PatientTimelineAPIView(APIView):
    """Full patient record: profile, allergies, history and a unified timeline. Every read is audited."""

    permission_classes = [IsAuthenticated, RoleAccessPermission]
    read_roles = Role.ADMINS + (Role.DOCTOR, Role.NURSE, Role.PATIENT)

    def get(self, request, patient_id):
        qs = Patient.objects.all()
        if request.user.role == Role.PATIENT:
            qs = qs.filter(user=request.user)
        try:
            patient = qs.get(pk=patient_id)
        except Patient.DoesNotExist:
            raise Http404
        AuditService.log(request, "read_record", "Patient", patient.pk)
        events = TimelineService.build(patient)
        for e in events:
            e["at"] = e["at"].isoformat()
        return Response({
            "patient": {"id": patient.pk, "patient_id": patient.patient_id, "name": patient.full_name, "age": patient.age,
                        "gender": patient.gender, "blood_group": patient.blood_group, "phone": patient.phone},
            "allergies": list(Allergy.objects.filter(patient=patient).values("allergen", "reaction", "severity")),
            "history": list(MedicalHistoryEntry.objects.filter(patient=patient).values("kind", "condition", "since", "notes")),
            "timeline": events,
        })
