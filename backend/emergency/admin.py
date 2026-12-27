from django.contrib import admin

from . import models


class EmergencyCaseAdmin(admin.ModelAdmin):
    list_display = ('id', 'case_number', 'patient', 'unidentified_name', 'unidentified_age_estimate', 'arrival_mode')
    search_fields = ('case_number', 'unidentified_name', 'chief_complaint')
    list_filter = ('arrival_mode', 'triage_level', 'status')


class TriageAssessmentAdmin(admin.ModelAdmin):
    list_display = ('id', 'case', 'triage_level', 'temperature_c', 'pulse_bpm', 'bp_systolic')
    list_filter = ('triage_level',)


class EmergencyTreatmentAdmin(admin.ModelAdmin):
    list_display = ('id', 'case', 'performed_at', 'performed_by')


admin.site.register(models.EmergencyCase, EmergencyCaseAdmin)
admin.site.register(models.TriageAssessment, TriageAssessmentAdmin)
admin.site.register(models.EmergencyTreatment, EmergencyTreatmentAdmin)
