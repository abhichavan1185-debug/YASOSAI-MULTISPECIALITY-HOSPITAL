from accounts.roles import Role
from core.views import ModelCollectionAPIView, ModelDetailAPIView

from . import models
from .serializers import EmployeeProfileSerializer, ShiftSerializer, ShiftAssignmentSerializer, AttendanceSerializer, LeaveRequestSerializer, SalaryRecordSerializer


class EmployeeProfileCollectionAPIView(ModelCollectionAPIView):
    model = models.EmployeeProfile
    serializer_class = EmployeeProfileSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.HR_MANAGER, Role.DOCTOR, Role.NURSE)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.HR_MANAGER)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)


class EmployeeProfileDetailAPIView(ModelDetailAPIView):
    model = models.EmployeeProfile
    serializer_class = EmployeeProfileSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.HR_MANAGER, Role.DOCTOR, Role.NURSE)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.HR_MANAGER)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)


class ShiftCollectionAPIView(ModelCollectionAPIView):
    model = models.Shift
    serializer_class = ShiftSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.HR_MANAGER)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.HR_MANAGER)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)


class ShiftDetailAPIView(ModelDetailAPIView):
    model = models.Shift
    serializer_class = ShiftSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.HR_MANAGER)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.HR_MANAGER)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)


class ShiftAssignmentCollectionAPIView(ModelCollectionAPIView):
    model = models.ShiftAssignment
    serializer_class = ShiftAssignmentSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.HR_MANAGER)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.HR_MANAGER)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)


class ShiftAssignmentDetailAPIView(ModelDetailAPIView):
    model = models.ShiftAssignment
    serializer_class = ShiftAssignmentSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.HR_MANAGER)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.HR_MANAGER)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)


class AttendanceCollectionAPIView(ModelCollectionAPIView):
    model = models.Attendance
    serializer_class = AttendanceSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.HR_MANAGER)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.HR_MANAGER)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)


class AttendanceDetailAPIView(ModelDetailAPIView):
    model = models.Attendance
    serializer_class = AttendanceSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.HR_MANAGER)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.HR_MANAGER)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)


class LeaveRequestCollectionAPIView(ModelCollectionAPIView):
    model = models.LeaveRequest
    serializer_class = LeaveRequestSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.HR_MANAGER)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.HR_MANAGER)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)


class LeaveRequestDetailAPIView(ModelDetailAPIView):
    model = models.LeaveRequest
    serializer_class = LeaveRequestSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.HR_MANAGER)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.HR_MANAGER)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)


class SalaryRecordCollectionAPIView(ModelCollectionAPIView):
    model = models.SalaryRecord
    serializer_class = SalaryRecordSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.HR_MANAGER, Role.ACCOUNTANT)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.HR_MANAGER)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)


class SalaryRecordDetailAPIView(ModelDetailAPIView):
    model = models.SalaryRecord
    serializer_class = SalaryRecordSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.HR_MANAGER, Role.ACCOUNTANT)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.HR_MANAGER)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)
