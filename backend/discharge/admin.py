from django.contrib import admin

from . import models


class DischargeRequestAdmin(admin.ModelAdmin):
    list_display = ('id', 'admission', 'status', 'requested_by', 'approved_by', 'approved_at')
    search_fields = ('remarks',)
    list_filter = ('status',)


class DischargeSummaryAdmin(admin.ModelAdmin):
    list_display = ('id', 'request', 'final_diagnosis', 'condition_at_discharge', 'follow_up_date', 'follow_up_notes')
    search_fields = ('final_diagnosis', 'follow_up_notes')
    list_filter = ('condition_at_discharge',)


admin.site.register(models.DischargeRequest, DischargeRequestAdmin)
admin.site.register(models.DischargeSummary, DischargeSummaryAdmin)
