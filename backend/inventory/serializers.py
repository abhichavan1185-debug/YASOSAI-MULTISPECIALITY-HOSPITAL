from rest_framework import serializers

from core.serializers import BaseModelSerializer

from . import models


class SupplierSerializer(BaseModelSerializer):
    class Meta:
        model = models.Supplier
        fields = "__all__"
        read_only_fields = []


class InventoryItemSerializer(BaseModelSerializer):
    class Meta:
        model = models.InventoryItem
        fields = "__all__"
        read_only_fields = []


class StockTransactionSerializer(BaseModelSerializer):
    class Meta:
        model = models.StockTransaction
        fields = "__all__"
        read_only_fields = ['performed_by']


class StockTransferSerializer(BaseModelSerializer):
    class Meta:
        model = models.StockTransfer
        fields = "__all__"
        read_only_fields = ['transferred_by']


class PurchaseOrderSerializer(BaseModelSerializer):
    class Meta:
        model = models.PurchaseOrder
        fields = "__all__"
        read_only_fields = ['created_by', 'status']


class PurchaseOrderItemSerializer(BaseModelSerializer):
    class Meta:
        model = models.PurchaseOrderItem
        fields = "__all__"
        read_only_fields = ['received_quantity']


class GoodsReceiptSerializer(BaseModelSerializer):
    class Meta:
        model = models.GoodsReceipt
        fields = "__all__"
        read_only_fields = ['received_by']


class GoodsReceiptItemSerializer(BaseModelSerializer):
    class Meta:
        model = models.GoodsReceiptItem
        fields = "__all__"
        read_only_fields = []
