from django.contrib import admin

from . import models


class EmployeeProfileAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'employee_code', 'department', 'designation', 'joining_date')
    search_fields = ('employee_code', 'designation', 'address')
    list_filter = ('is_active',)


class ShiftAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'start_time', 'end_time')
    search_fields = ('name',)


class ShiftAssignmentAdmin(admin.ModelAdmin):
    list_display = ('id', 'employee', 'shift', 'date', 'ward')


class AttendanceAdmin(admin.ModelAdmin):
    list_display = ('id', 'employee', 'date', 'status', 'check_in', 'check_out')
    search_fields = ('notes',)
    list_filter = ('status',)


class LeaveRequestAdmin(admin.ModelAdmin):
    list_display = ('id', 'employee', 'leave_type', 'start_date', 'end_date', 'reason')
    search_fields = ('reason',)
    list_filter = ('leave_type', 'status')


class SalaryRecordAdmin(admin.ModelAdmin):
    list_display = ('id', 'employee', 'month', 'year', 'basic', 'allowances')
    list_filter = ('status',)


admin.site.register(models.EmployeeProfile, EmployeeProfileAdmin)
admin.site.register(models.Shift, ShiftAdmin)
admin.site.register(models.ShiftAssignment, ShiftAssignmentAdmin)
admin.site.register(models.Attendance, AttendanceAdmin)
admin.site.register(models.LeaveRequest, LeaveRequestAdmin)
admin.site.register(models.SalaryRecord, SalaryRecordAdmin)
