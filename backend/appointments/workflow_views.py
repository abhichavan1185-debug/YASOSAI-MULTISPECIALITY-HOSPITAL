from datetime import date

from django.http import Http404
from rest_framework import serializers
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.roles import Role
from core.audit import AuditService
from core.permissions import RoleAccessPermission
from doctors.models import Doctor
from opd.serializers import OPDVisitSerializer

from .models import Appointment
from .serializers import AppointmentSerializer
from .services import AppointmentService


def parse_date(value):
    try:
        return date.fromisoformat(value)
    except (TypeError, ValueError):
        raise serializers.ValidationError({"date": "Provide a date as YYYY-MM-DD."})


class AppointmentOwnedMixin:
    def get_appointment(self, request, pk):
        qs = Appointment.objects.select_related("patient", "doctor__user", "department")
        if request.user.role == Role.PATIENT:
            qs = qs.filter(patient__user=request.user)
        try:
            return qs.get(pk=pk)
        except Appointment.DoesNotExist:
            raise Http404


class AvailableSlotsAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        day = parse_date(request.query_params.get("date"))
        try:
            doctor = Doctor.objects.get(pk=request.query_params.get("doctor"))
        except (Doctor.DoesNotExist, ValueError, TypeError):
            raise serializers.ValidationError({"doctor": "A valid doctor is required."})
        return Response({"doctor": doctor.pk, "date": day.isoformat(), "slots": AppointmentService.available_slots(doctor, day)})


class AppointmentCancelAPIView(AppointmentOwnedMixin, APIView):
    permission_classes = [IsAuthenticated, RoleAccessPermission]
    write_roles = Role.ADMINS + (Role.RECEPTIONIST, Role.DOCTOR, Role.PATIENT)

    def post(self, request, pk):
        appt = AppointmentService.cancel(self.get_appointment(request, pk), request.data.get("reason", ""), request.user)
        AuditService.log(request, "appointment_cancel", "Appointment", appt.pk)
        return Response(AppointmentSerializer(appt, context={"request": request}).data)


class AppointmentRescheduleAPIView(AppointmentOwnedMixin, APIView):
    permission_classes = [IsAuthenticated, RoleAccessPermission]
    write_roles = Role.ADMINS + (Role.RECEPTIONIST, Role.DOCTOR, Role.PATIENT)

    def post(self, request, pk):
        from datetime import time

        appt = self.get_appointment(request, pk)
        try:
            start = time.fromisoformat(request.data.get("start_time", ""))
            end = time.fromisoformat(request.data.get("end_time", ""))
        except ValueError:
            raise serializers.ValidationError("start_time and end_time are required (HH:MM[:SS]).")
        new = AppointmentService.reschedule(appt, parse_date(request.data.get("appointment_date")), start, end, request.user)
        AuditService.log(request, "appointment_reschedule", "Appointment", new.pk, detail={"from": appt.pk})
        return Response(AppointmentSerializer(new, context={"request": request}).data, status=201)


class AppointmentCheckInAPIView(AppointmentOwnedMixin, APIView):
    permission_classes = [IsAuthenticated, RoleAccessPermission]
    write_roles = Role.ADMINS + (Role.RECEPTIONIST, Role.NURSE)

    def post(self, request, pk):
        visit = AppointmentService.check_in(self.get_appointment(request, pk), request.user)
        AuditService.log(request, "appointment_check_in", "Appointment", pk)
        return Response(OPDVisitSerializer(visit, context={"request": request}).data, status=201)
