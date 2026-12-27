from accounts.roles import Role
from core.views import ModelCollectionAPIView, ModelDetailAPIView

from . import models
from .serializers import NursingAssignmentSerializer, PatientVitalsSerializer, MedicationAdministrationSerializer, NursingNoteSerializer, CarePlanSerializer


class NursingAssignmentCollectionAPIView(ModelCollectionAPIView):
    model = models.NursingAssignment
    serializer_class = NursingAssignmentSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)


class NursingAssignmentDetailAPIView(ModelDetailAPIView):
    model = models.NursingAssignment
    serializer_class = NursingAssignmentSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)


class PatientVitalsCollectionAPIView(ModelCollectionAPIView):
    model = models.PatientVitals
    serializer_class = PatientVitalsSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)


class PatientVitalsDetailAPIView(ModelDetailAPIView):
    model = models.PatientVitals
    serializer_class = PatientVitalsSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)


class MedicationAdministrationCollectionAPIView(ModelCollectionAPIView):
    model = models.MedicationAdministration
    serializer_class = MedicationAdministrationSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)


class MedicationAdministrationDetailAPIView(ModelDetailAPIView):
    model = models.MedicationAdministration
    serializer_class = MedicationAdministrationSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)


class NursingNoteCollectionAPIView(ModelCollectionAPIView):
    model = models.NursingNote
    serializer_class = NursingNoteSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)


class NursingNoteDetailAPIView(ModelDetailAPIView):
    model = models.NursingNote
    serializer_class = NursingNoteSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)


class CarePlanCollectionAPIView(ModelCollectionAPIView):
    model = models.CarePlan
    serializer_class = CarePlanSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)


class CarePlanDetailAPIView(ModelDetailAPIView):
    model = models.CarePlan
    serializer_class = CarePlanSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)
