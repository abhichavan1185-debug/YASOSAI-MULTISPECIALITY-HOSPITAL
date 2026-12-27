from django.contrib import admin

from . import models


class MedicalRecordAdmin(admin.ModelAdmin):
    list_display = ('id', 'patient', 'doctor', 'record_type', 'title', 'source_app')
    search_fields = ('title', 'source_app', 'source_id')
    list_filter = ('record_type',)


class TreatmentHistoryAdmin(admin.ModelAdmin):
    list_display = ('id', 'patient', 'doctor', 'condition', 'started_on', 'ended_on')
    search_fields = ('condition', 'outcome')


admin.site.register(models.MedicalRecord, MedicalRecordAdmin)
admin.site.register(models.TreatmentHistory, TreatmentHistoryAdmin)
