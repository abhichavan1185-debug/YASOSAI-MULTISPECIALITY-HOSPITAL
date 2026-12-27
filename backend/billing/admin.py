from django.contrib import admin
from . import models


class HospitalSettingsAdmin(admin.ModelAdmin):
    list_display = ("name", "location", "contact_number", "gstin", "state_name")


class TaxConfigurationAdmin(admin.ModelAdmin):
    list_display = ("name", "hsn_sac_code", "rate", "tax_type", "is_active")
    list_filter = ("tax_type", "is_active")
    search_fields = ("name", "hsn_sac_code")


class ServiceChargeAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "category", "price", "hsn_sac_code", "is_active")
    search_fields = ("code", "name", "hsn_sac_code")
    list_filter = ("category", "is_active")


class InvoiceItemInline(admin.TabularInline):
    model = models.InvoiceItem
    extra = 0
    fields = ("category", "description", "hsn_sac", "quantity", "unit_price", "discount_amount", "tax_type", "gst_rate", "amount")
    readonly_fields = ("amount",)


class InvoiceAdmin(admin.ModelAdmin):
    list_display = ("invoice_number", "patient", "invoice_type", "doctor", "total_amount", "amount_paid", "balance_due", "status", "invoice_date")
    search_fields = ("invoice_number", "patient__first_name", "patient__last_name", "patient__patient_id", "notes")
    list_filter = ("invoice_type", "status", "is_inter_state", "invoice_date")
    inlines = [InvoiceItemInline]


class InvoiceItemAdmin(admin.ModelAdmin):
    list_display = ("id", "invoice", "category", "description", "hsn_sac", "quantity", "unit_price", "amount")
    search_fields = ("description", "hsn_sac", "source_type", "source_id")
    list_filter = ("category", "tax_type")


class PaymentAdmin(admin.ModelAdmin):
    list_display = ("receipt_number", "patient", "invoice", "payment_type", "method", "amount", "paid_at")
    search_fields = ("receipt_number", "reference", "bank_name", "patient__first_name", "patient__last_name")
    list_filter = ("payment_type", "method", "paid_at")


class CreditNoteAdmin(admin.ModelAdmin):
    list_display = ("credit_note_number", "invoice", "patient", "amount", "created_at")
    search_fields = ("credit_note_number", "reason", "patient__first_name", "patient__last_name")


admin.site.register(models.HospitalSettings, HospitalSettingsAdmin)
admin.site.register(models.TaxConfiguration, TaxConfigurationAdmin)
admin.site.register(models.ServiceCharge, ServiceChargeAdmin)
admin.site.register(models.Invoice, InvoiceAdmin)
admin.site.register(models.InvoiceItem, InvoiceItemAdmin)
admin.site.register(models.Payment, PaymentAdmin)
admin.site.register(models.CreditNote, CreditNoteAdmin)
