from accounts.roles import Role
from core.views import ModelCollectionAPIView, ModelDetailAPIView

from .services import EmergencyService
from . import models
from .serializers import EmergencyCaseSerializer, TriageAssessmentSerializer, EmergencyTreatmentSerializer


class EmergencyCaseCollectionAPIView(ModelCollectionAPIView):
    model = models.EmergencyCase
    serializer_class = EmergencyCaseSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE, Role.RECEPTIONIST)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE, Role.RECEPTIONIST)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)
    patient_field = 'patient'


class EmergencyCaseDetailAPIView(ModelDetailAPIView):
    model = models.EmergencyCase
    serializer_class = EmergencyCaseSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE, Role.RECEPTIONIST)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE, Role.RECEPTIONIST)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)
    patient_field = 'patient'


class TriageAssessmentCollectionAPIView(ModelCollectionAPIView):
    model = models.TriageAssessment
    serializer_class = TriageAssessmentSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE, Role.RECEPTIONIST)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE, Role.RECEPTIONIST)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)


class TriageAssessmentDetailAPIView(ModelDetailAPIView):
    model = models.TriageAssessment
    serializer_class = TriageAssessmentSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE, Role.RECEPTIONIST)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE, Role.RECEPTIONIST)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)


class EmergencyTreatmentCollectionAPIView(ModelCollectionAPIView):
    model = models.EmergencyTreatment
    serializer_class = EmergencyTreatmentSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE, Role.RECEPTIONIST)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE, Role.RECEPTIONIST)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)


class EmergencyTreatmentDetailAPIView(ModelDetailAPIView):
    model = models.EmergencyTreatment
    serializer_class = EmergencyTreatmentSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE, Role.RECEPTIONIST)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE, Role.RECEPTIONIST)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)
