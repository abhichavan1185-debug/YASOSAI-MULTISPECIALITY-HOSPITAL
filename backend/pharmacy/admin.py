from django.contrib import admin

from . import models


class MedicineAdmin(admin.ModelAdmin):
    list_display = ('id', 'code', 'brand_name', 'generic_name', 'form', 'strength')
    search_fields = ('code', 'brand_name', 'generic_name')
    list_filter = ('form', 'requires_prescription', 'is_active')


class MedicineBatchAdmin(admin.ModelAdmin):
    list_display = ('id', 'medicine', 'batch_number', 'expiry_date', 'quantity_received', 'quantity_available')
    search_fields = ('batch_number',)


class PrescriptionAdmin(admin.ModelAdmin):
    list_display = ('id', 'rx_number', 'patient', 'doctor', 'opd_visit', 'admission')
    search_fields = ('rx_number',)
    list_filter = ('status',)


class PrescriptionItemAdmin(admin.ModelAdmin):
    list_display = ('id', 'prescription', 'medicine', 'dosage', 'frequency', 'duration_days')
    search_fields = ('dosage', 'frequency', 'instructions')


class DispenseAdmin(admin.ModelAdmin):
    list_display = ('id', 'dispense_number', 'patient', 'prescription', 'admission', 'total_amount')
    search_fields = ('dispense_number',)


class DispenseItemAdmin(admin.ModelAdmin):
    list_display = ('id', 'dispense', 'medicine', 'batch', 'quantity', 'returned_quantity')


class MedicineReturnAdmin(admin.ModelAdmin):
    list_display = ('id', 'dispense_item', 'quantity', 'reason', 'restock', 'refund_amount')
    search_fields = ('reason',)
    list_filter = ('restock',)


admin.site.register(models.Medicine, MedicineAdmin)
admin.site.register(models.MedicineBatch, MedicineBatchAdmin)
admin.site.register(models.Prescription, PrescriptionAdmin)
admin.site.register(models.PrescriptionItem, PrescriptionItemAdmin)
admin.site.register(models.Dispense, DispenseAdmin)
admin.site.register(models.DispenseItem, DispenseItemAdmin)
admin.site.register(models.MedicineReturn, MedicineReturnAdmin)
