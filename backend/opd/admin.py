from django.contrib import admin

from . import models


class OPDVisitAdmin(admin.ModelAdmin):
    list_display = ('id', 'patient', 'doctor', 'department', 'appointment', 'visit_date')
    search_fields = ('chief_complaint',)
    list_filter = ('status', 'is_follow_up')


class OPDVitalsAdmin(admin.ModelAdmin):
    list_display = ('id', 'visit', 'temperature_c', 'pulse_bpm', 'bp_systolic', 'bp_diastolic')


class ConsultationAdmin(admin.ModelAdmin):
    list_display = ('id', 'visit', 'diagnosis', 'icd_code', 'follow_up_date', 'created_by')
    search_fields = ('diagnosis', 'icd_code')


class InvestigationRequestAdmin(admin.ModelAdmin):
    list_display = ('id', 'visit', 'kind', 'name', 'notes', 'status')
    search_fields = ('name', 'notes')
    list_filter = ('kind', 'status')


admin.site.register(models.OPDVisit, OPDVisitAdmin)
admin.site.register(models.OPDVitals, OPDVitalsAdmin)
admin.site.register(models.Consultation, ConsultationAdmin)
admin.site.register(models.InvestigationRequest, InvestigationRequestAdmin)
