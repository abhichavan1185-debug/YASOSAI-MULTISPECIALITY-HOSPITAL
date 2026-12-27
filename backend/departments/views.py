from accounts.roles import Role
from core.views import ModelCollectionAPIView, ModelDetailAPIView

from . import models
from .serializers import DepartmentSerializer


class DepartmentCollectionAPIView(ModelCollectionAPIView):
    model = models.Department
    serializer_class = DepartmentSerializer
    read_roles = Role.STAFF
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)


class DepartmentDetailAPIView(ModelDetailAPIView):
    model = models.Department
    serializer_class = DepartmentSerializer
    read_roles = Role.STAFF
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)
