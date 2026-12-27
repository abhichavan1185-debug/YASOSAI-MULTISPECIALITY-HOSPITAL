from django.contrib import admin

from . import models


class RadiologyStudyAdmin(admin.ModelAdmin):
    list_display = ('id', 'code', 'name', 'modality', 'body_part', 'price')
    search_fields = ('code', 'name', 'body_part')
    list_filter = ('modality', 'is_active')


class RadiologyOrderAdmin(admin.ModelAdmin):
    list_display = ('id', 'order_number', 'patient', 'doctor', 'study', 'opd_visit')
    search_fields = ('order_number', 'clinical_information')
    list_filter = ('status', 'priority')


class RadiologyReportAdmin(admin.ModelAdmin):
    list_display = ('id', 'order', 'reported_by', 'is_final')
    list_filter = ('is_final',)


class RadiologyImageAdmin(admin.ModelAdmin):
    list_display = ('id', 'order', 'image', 'caption', 'uploaded_by')
    search_fields = ('caption',)


admin.site.register(models.RadiologyStudy, RadiologyStudyAdmin)
admin.site.register(models.RadiologyOrder, RadiologyOrderAdmin)
admin.site.register(models.RadiologyReport, RadiologyReportAdmin)
admin.site.register(models.RadiologyImage, RadiologyImageAdmin)
