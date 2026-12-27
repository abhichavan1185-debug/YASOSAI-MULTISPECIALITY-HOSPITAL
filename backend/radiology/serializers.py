from rest_framework import serializers

from core.serializers import BaseModelSerializer

from . import models


class RadiologyStudySerializer(BaseModelSerializer):
    class Meta:
        model = models.RadiologyStudy
        fields = "__all__"
        read_only_fields = []


class RadiologyOrderSerializer(BaseModelSerializer):
    class Meta:
        model = models.RadiologyOrder
        fields = "__all__"
        read_only_fields = ['created_by']


class RadiologyReportSerializer(BaseModelSerializer):
    class Meta:
        model = models.RadiologyReport
        fields = "__all__"
        read_only_fields = ['reported_by', 'is_final']


class RadiologyImageSerializer(BaseModelSerializer):
    class Meta:
        model = models.RadiologyImage
        fields = "__all__"
        read_only_fields = ['uploaded_by']
