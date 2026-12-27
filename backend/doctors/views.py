from accounts.roles import Role
from core.views import ModelCollectionAPIView, ModelDetailAPIView

from .rules import DoctorRules
from . import models
from .serializers import DoctorSerializer, DoctorScheduleSerializer, DoctorLeaveSerializer


class DoctorCollectionAPIView(ModelCollectionAPIView):
    model = models.Doctor
    serializer_class = DoctorSerializer
    read_roles = Role.ALL
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)


class DoctorDetailAPIView(ModelDetailAPIView):
    model = models.Doctor
    serializer_class = DoctorSerializer
    read_roles = Role.ALL
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)


class DoctorScheduleCollectionAPIView(ModelCollectionAPIView):
    model = models.DoctorSchedule
    serializer_class = DoctorScheduleSerializer
    read_roles = Role.ALL
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)


class DoctorScheduleDetailAPIView(ModelDetailAPIView):
    model = models.DoctorSchedule
    serializer_class = DoctorScheduleSerializer
    read_roles = Role.ALL
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)


class DoctorLeaveCollectionAPIView(ModelCollectionAPIView):
    model = models.DoctorLeave
    serializer_class = DoctorLeaveSerializer
    read_roles = Role.ALL
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.HR_MANAGER)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)


class DoctorLeaveDetailAPIView(ModelDetailAPIView):
    model = models.DoctorLeave
    serializer_class = DoctorLeaveSerializer
    read_roles = Role.ALL
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.DOCTOR, Role.HR_MANAGER)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)
