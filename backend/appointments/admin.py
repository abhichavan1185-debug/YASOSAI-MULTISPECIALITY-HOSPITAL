from django.contrib import admin

from . import models


class AppointmentAdmin(admin.ModelAdmin):
    list_display = ('id', 'patient', 'doctor', 'department', 'appointment_date', 'start_time')
    search_fields = ('reason', 'cancel_reason')
    list_filter = ('status', 'appointment_type')


admin.site.register(models.Appointment, AppointmentAdmin)
