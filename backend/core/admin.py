from django.contrib import admin

from .models import Sequence


class SequenceAdmin(admin.ModelAdmin):
    list_display = ("name", "value")
    search_fields = ("name",)


admin.site.register(Sequence, SequenceAdmin)
