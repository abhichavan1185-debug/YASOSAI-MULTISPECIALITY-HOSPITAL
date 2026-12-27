from rest_framework import serializers

from core.serializers import BaseModelSerializer

from . import models


class DepartmentSerializer(BaseModelSerializer):
    class Meta:
        model = models.Department
        fields = "__all__"
        read_only_fields = []
