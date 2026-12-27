from django.contrib import admin

from . import models


class NursingAssignmentAdmin(admin.ModelAdmin):
    list_display = ('id', 'admission', 'nurse', 'shift', 'start_date', 'end_date')
    search_fields = ('notes',)
    list_filter = ('shift',)


class PatientVitalsAdmin(admin.ModelAdmin):
    list_display = ('id', 'admission', 'recorded_at', 'temperature_c', 'pulse_bpm', 'bp_systolic')


class MedicationAdministrationAdmin(admin.ModelAdmin):
    list_display = ('id', 'admission', 'medicine', 'dose', 'route', 'scheduled_at')
    search_fields = ('dose', 'route', 'notes')
    list_filter = ('status',)


class NursingNoteAdmin(admin.ModelAdmin):
    list_display = ('id', 'admission', 'category', 'written_by')
    search_fields = ('category',)


class CarePlanAdmin(admin.ModelAdmin):
    list_display = ('id', 'admission', 'problem', 'goal', 'status', 'start_date')
    search_fields = ('problem', 'goal')
    list_filter = ('status',)


admin.site.register(models.NursingAssignment, NursingAssignmentAdmin)
admin.site.register(models.PatientVitals, PatientVitalsAdmin)
admin.site.register(models.MedicationAdministration, MedicationAdministrationAdmin)
admin.site.register(models.NursingNote, NursingNoteAdmin)
admin.site.register(models.CarePlan, CarePlanAdmin)
