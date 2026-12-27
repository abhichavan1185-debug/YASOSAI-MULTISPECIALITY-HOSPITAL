from accounts.roles import Role
from core.views import ModelCollectionAPIView, ModelDetailAPIView

from .services import AppointmentService
from . import models
from .serializers import AppointmentSerializer


class AppointmentCollectionAPIView(ModelCollectionAPIView):
    model = models.Appointment
    serializer_class = AppointmentSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.RECEPTIONIST, Role.DOCTOR, Role.NURSE, Role.BILLING_EXECUTIVE, Role.PATIENT)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.RECEPTIONIST, Role.DOCTOR, Role.PATIENT)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.RECEPTIONIST)
    patient_field = 'patient'

    def perform_create(self, serializer):
        return AppointmentService.create(serializer, self.request.user)


class AppointmentDetailAPIView(ModelDetailAPIView):
    model = models.Appointment
    serializer_class = AppointmentSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.RECEPTIONIST, Role.DOCTOR, Role.NURSE, Role.BILLING_EXECUTIVE, Role.PATIENT)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.RECEPTIONIST, Role.DOCTOR, Role.PATIENT)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.RECEPTIONIST)
    patient_field = 'patient'
