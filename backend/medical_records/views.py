from accounts.roles import Role
from core.views import ModelCollectionAPIView, ModelDetailAPIView

from . import models
from .serializers import MedicalRecordSerializer, TreatmentHistorySerializer


class MedicalRecordCollectionAPIView(ModelCollectionAPIView):
    model = models.MedicalRecord
    serializer_class = MedicalRecordSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE, Role.PATIENT)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)
    patient_field = 'patient'


class MedicalRecordDetailAPIView(ModelDetailAPIView):
    model = models.MedicalRecord
    serializer_class = MedicalRecordSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE, Role.PATIENT)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)
    patient_field = 'patient'


class TreatmentHistoryCollectionAPIView(ModelCollectionAPIView):
    model = models.TreatmentHistory
    serializer_class = TreatmentHistorySerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE, Role.PATIENT)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)
    patient_field = 'patient'


class TreatmentHistoryDetailAPIView(ModelDetailAPIView):
    model = models.TreatmentHistory
    serializer_class = TreatmentHistorySerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE, Role.PATIENT)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)
    patient_field = 'patient'
