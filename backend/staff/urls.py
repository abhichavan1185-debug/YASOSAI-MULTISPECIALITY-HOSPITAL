from django.urls import path

from core.registry import ResourceRegistry

from . import views

app_name = "staff"

ResourceRegistry.register("staff", "employee-profiles", views.EmployeeProfileCollectionAPIView)
ResourceRegistry.register("staff", "shifts", views.ShiftCollectionAPIView)
ResourceRegistry.register("staff", "shift-assignments", views.ShiftAssignmentCollectionAPIView)
ResourceRegistry.register("staff", "attendance", views.AttendanceCollectionAPIView)
ResourceRegistry.register("staff", "leave-requests", views.LeaveRequestCollectionAPIView)
ResourceRegistry.register("staff", "salary-records", views.SalaryRecordCollectionAPIView)

urlpatterns = [
    path("employee-profiles/", views.EmployeeProfileCollectionAPIView.as_view(), name="employee-profiles"),
    path("employee-profiles/<int:pk>/", views.EmployeeProfileDetailAPIView.as_view(), name="employee-profiles-detail"),
    path("shifts/", views.ShiftCollectionAPIView.as_view(), name="shifts"),
    path("shifts/<int:pk>/", views.ShiftDetailAPIView.as_view(), name="shifts-detail"),
    path("shift-assignments/", views.ShiftAssignmentCollectionAPIView.as_view(), name="shift-assignments"),
    path("shift-assignments/<int:pk>/", views.ShiftAssignmentDetailAPIView.as_view(), name="shift-assignments-detail"),
    path("attendance/", views.AttendanceCollectionAPIView.as_view(), name="attendance"),
    path("attendance/<int:pk>/", views.AttendanceDetailAPIView.as_view(), name="attendance-detail"),
    path("leave-requests/", views.LeaveRequestCollectionAPIView.as_view(), name="leave-requests"),
    path("leave-requests/<int:pk>/", views.LeaveRequestDetailAPIView.as_view(), name="leave-requests-detail"),
    path("salary-records/", views.SalaryRecordCollectionAPIView.as_view(), name="salary-records"),
    path("salary-records/<int:pk>/", views.SalaryRecordDetailAPIView.as_view(), name="salary-records-detail"),
]
