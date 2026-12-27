from django.contrib import admin

from . import models


class LabTestAdmin(admin.ModelAdmin):
    list_display = ('id', 'code', 'name', 'category', 'sample_type', 'price')
    search_fields = ('code', 'name', 'category')
    list_filter = ('is_active',)


class LabTestParameterAdmin(admin.ModelAdmin):
    list_display = ('id', 'test', 'name', 'unit', 'ref_low', 'ref_high')
    search_fields = ('name', 'unit', 'reference_text')


class LabOrderAdmin(admin.ModelAdmin):
    list_display = ('id', 'order_number', 'patient', 'doctor', 'opd_visit', 'admission')
    search_fields = ('order_number', 'clinical_notes')
    list_filter = ('status', 'priority')


class LabOrderItemAdmin(admin.ModelAdmin):
    list_display = ('id', 'order', 'test', 'price')


class LabSampleAdmin(admin.ModelAdmin):
    list_display = ('id', 'order', 'barcode', 'sample_type', 'status', 'collected_at')
    search_fields = ('barcode', 'sample_type', 'notes')
    list_filter = ('status',)


class LabResultAdmin(admin.ModelAdmin):
    list_display = ('id', 'order_item', 'parameter', 'value', 'numeric_value', 'flag')
    search_fields = ('value', 'remarks')
    list_filter = ('flag',)


admin.site.register(models.LabTest, LabTestAdmin)
admin.site.register(models.LabTestParameter, LabTestParameterAdmin)
admin.site.register(models.LabOrder, LabOrderAdmin)
admin.site.register(models.LabOrderItem, LabOrderItemAdmin)
admin.site.register(models.LabSample, LabSampleAdmin)
admin.site.register(models.LabResult, LabResultAdmin)
