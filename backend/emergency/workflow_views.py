from django.http import Http404
from rest_framework import serializers
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.roles import Role
from admissions.models import Admission
from admissions.serializers import AdmissionSerializer
from core.audit import AuditService
from core.permissions import RoleAccessPermission
from departments.models import Department
from doctors.models import Doctor
from patients.models import Patient
from wards.models import Bed

from .models import EmergencyCase
from .serializers import EmergencyCaseSerializer, TriageAssessmentSerializer
from .services import EmergencyService


class CaseBase(APIView):
    permission_classes = [IsAuthenticated, RoleAccessPermission]
    write_roles = Role.ADMINS + (Role.DOCTOR, Role.NURSE, Role.RECEPTIONIST)

    def get_case(self, pk):
        try:
            return EmergencyCase.objects.select_related("patient", "assigned_doctor__user", "bed__ward").get(pk=pk)
        except EmergencyCase.DoesNotExist:
            raise Http404

    @staticmethod
    def lookup(model, pk, field):
        try:
            return model.objects.get(pk=pk)
        except (model.DoesNotExist, ValueError, TypeError):
            raise serializers.ValidationError({field: f"A valid {field} is required."})

    def out(self, case, request):
        case.refresh_from_db()
        return Response(EmergencyCaseSerializer(case, context={"request": request}).data)


class TriageAPIView(CaseBase):
    write_roles = Role.ADMINS + (Role.DOCTOR, Role.NURSE)

    def post(self, request, pk):
        a = EmergencyService.triage(self.get_case(pk), request.data, request.user)
        AuditService.log(request, "er_triage", "EmergencyCase", pk)
        return Response(TriageAssessmentSerializer(a, context={"request": request}).data, status=201)


class AssignDoctorAPIView(CaseBase):
    def post(self, request, pk):
        doctor = self.lookup(Doctor, request.data.get("doctor"), "doctor")
        return self.out(EmergencyService.assign_doctor(self.get_case(pk), doctor), request)


class AllocateBedAPIView(CaseBase):
    def post(self, request, pk):
        bed = self.lookup(Bed, request.data.get("bed"), "bed")
        return self.out(EmergencyService.allocate_bed(self.get_case(pk), bed), request)


class ConvertToAdmissionAPIView(CaseBase):
    write_roles = Role.ADMINS + (Role.DOCTOR, Role.RECEPTIONIST)

    def post(self, request, pk):
        d = request.data
        case = self.get_case(pk)
        doctor = self.lookup(Doctor, d.get("attending_doctor") or (case.assigned_doctor_id), "attending_doctor")
        dept = self.lookup(Department, d.get("department") or doctor.department_id, "department")
        patient = Patient.objects.filter(pk=d.get("patient")).first() if d.get("patient") else None
        bed = Bed.objects.filter(pk=d.get("bed")).first() if d.get("bed") else None
        adm = EmergencyService.convert_to_admission(case, request.user, doctor=doctor, department=dept, diagnosis=d.get("provisional_diagnosis", ""), patient=patient, bed=bed)
        AuditService.log(request, "er_admit", "EmergencyCase", pk, detail={"admission": adm.pk})
        return Response(AdmissionSerializer(Admission.objects.get(pk=adm.pk), context={"request": request}).data, status=201)
