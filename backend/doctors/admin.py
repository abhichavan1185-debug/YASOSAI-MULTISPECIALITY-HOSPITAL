from django.contrib import admin

from . import models


class DoctorAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'department', 'specialization', 'qualifications', 'registration_number')
    search_fields = ('specialization', 'qualifications', 'registration_number')
    list_filter = ('is_available',)


class DoctorScheduleAdmin(admin.ModelAdmin):
    list_display = ('id', 'doctor', 'weekday', 'start_time', 'end_time', 'slot_minutes')
    list_filter = ('weekday', 'is_active')


class DoctorLeaveAdmin(admin.ModelAdmin):
    list_display = ('id', 'doctor', 'start_date', 'end_date', 'reason', 'status')
    search_fields = ('reason',)
    list_filter = ('status',)


admin.site.register(models.Doctor, DoctorAdmin)
admin.site.register(models.DoctorSchedule, DoctorScheduleAdmin)
admin.site.register(models.DoctorLeave, DoctorLeaveAdmin)
