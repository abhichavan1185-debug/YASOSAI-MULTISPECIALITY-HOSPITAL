from rest_framework import serializers

from core.serializers import BaseModelSerializer

from .services import PharmacyService
from . import models


class MedicineSerializer(BaseModelSerializer):
    class Meta:
        model = models.Medicine
        fields = "__all__"
        read_only_fields = []


class MedicineBatchSerializer(BaseModelSerializer):
    class Meta:
        model = models.MedicineBatch
        fields = "__all__"
        read_only_fields = []


class PrescriptionSerializer(BaseModelSerializer):
    class Meta:
        model = models.Prescription
        fields = "__all__"
        read_only_fields = ['status']


class PrescriptionItemSerializer(BaseModelSerializer):
    class Meta:
        model = models.PrescriptionItem
        fields = "__all__"
        read_only_fields = ['dispensed_quantity']

    def validate(self, attrs):
        attrs = super().validate(attrs)
        PharmacyService.validate_item(attrs, self.instance)
        return attrs


class DispenseSerializer(BaseModelSerializer):
    class Meta:
        model = models.Dispense
        fields = "__all__"
        read_only_fields = ['dispensed_by']


class DispenseItemSerializer(BaseModelSerializer):
    class Meta:
        model = models.DispenseItem
        fields = "__all__"
        read_only_fields = []


class MedicineReturnSerializer(BaseModelSerializer):
    class Meta:
        model = models.MedicineReturn
        fields = "__all__"
        read_only_fields = ['returned_by']
