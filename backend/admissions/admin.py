from django.contrib import admin

from . import models


class AdmissionAdmin(admin.ModelAdmin):
    list_display = ('id', 'admission_no', 'patient', 'attending_doctor', 'department', 'bed')
    search_fields = ('admission_no', 'provisional_diagnosis')
    list_filter = ('admission_type', 'status')


class BedHistoryAdmin(admin.ModelAdmin):
    list_display = ('id', 'admission', 'bed', 'assigned_at', 'released_at', 'reason')
    search_fields = ('reason',)


admin.site.register(models.Admission, AdmissionAdmin)
admin.site.register(models.BedHistory, BedHistoryAdmin)
