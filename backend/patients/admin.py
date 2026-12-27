from django.contrib import admin

from . import models


class PatientAdmin(admin.ModelAdmin):
    list_display = ('id', 'patient_id', 'first_name', 'last_name', 'date_of_birth', 'gender')
    search_fields = ('patient_id', 'first_name', 'last_name')
    list_filter = ('gender', 'blood_group', 'is_active')


class AllergyAdmin(admin.ModelAdmin):
    list_display = ('id', 'patient', 'allergen', 'reaction', 'severity')
    search_fields = ('allergen', 'reaction')
    list_filter = ('severity',)


class EmergencyContactAdmin(admin.ModelAdmin):
    list_display = ('id', 'patient', 'name', 'relationship', 'phone', 'address')
    search_fields = ('name', 'relationship', 'phone')
    list_filter = ('is_primary',)


class MedicalHistoryEntryAdmin(admin.ModelAdmin):
    list_display = ('id', 'patient', 'kind', 'condition', 'since')
    search_fields = ('condition',)
    list_filter = ('kind',)


class PatientDocumentAdmin(admin.ModelAdmin):
    list_display = ('id', 'patient', 'title', 'doc_type', 'file', 'uploaded_by')
    search_fields = ('title', 'doc_type')


admin.site.register(models.Patient, PatientAdmin)
admin.site.register(models.Allergy, AllergyAdmin)
admin.site.register(models.EmergencyContact, EmergencyContactAdmin)
admin.site.register(models.MedicalHistoryEntry, MedicalHistoryEntryAdmin)
admin.site.register(models.PatientDocument, PatientDocumentAdmin)
