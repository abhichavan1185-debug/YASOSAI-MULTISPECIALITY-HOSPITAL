from accounts.roles import Role
from core.views import ModelCollectionAPIView, ModelDetailAPIView

from .services import SurgeryService
from . import models
from .serializers import OTRoomSerializer, SurgerySerializer, PreOpChecklistSerializer, PostOpNoteSerializer


class OTRoomCollectionAPIView(ModelCollectionAPIView):
    model = models.OTRoom
    serializer_class = OTRoomSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)


class OTRoomDetailAPIView(ModelDetailAPIView):
    model = models.OTRoom
    serializer_class = OTRoomSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)


class SurgeryCollectionAPIView(ModelCollectionAPIView):
    model = models.Surgery
    serializer_class = SurgerySerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)
    patient_field = 'patient'

    def perform_create(self, serializer):
        return SurgeryService.save(serializer, self.request.user)


class SurgeryDetailAPIView(ModelDetailAPIView):
    model = models.Surgery
    serializer_class = SurgerySerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)
    patient_field = 'patient'

    def perform_update(self, serializer):
        return SurgeryService.save(serializer, self.request.user)


class PreOpChecklistCollectionAPIView(ModelCollectionAPIView):
    model = models.PreOpChecklist
    serializer_class = PreOpChecklistSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)


class PreOpChecklistDetailAPIView(ModelDetailAPIView):
    model = models.PreOpChecklist
    serializer_class = PreOpChecklistSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)


class PostOpNoteCollectionAPIView(ModelCollectionAPIView):
    model = models.PostOpNote
    serializer_class = PostOpNoteSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)


class PostOpNoteDetailAPIView(ModelDetailAPIView):
    model = models.PostOpNote
    serializer_class = PostOpNoteSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.NURSE)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)
