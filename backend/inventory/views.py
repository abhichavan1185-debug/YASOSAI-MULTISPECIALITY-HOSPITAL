from accounts.roles import Role
from core.views import ModelCollectionAPIView, ModelDetailAPIView

from . import models
from .serializers import SupplierSerializer, InventoryItemSerializer, StockTransactionSerializer, StockTransferSerializer, PurchaseOrderSerializer, PurchaseOrderItemSerializer, GoodsReceiptSerializer, GoodsReceiptItemSerializer


class SupplierCollectionAPIView(ModelCollectionAPIView):
    model = models.Supplier
    serializer_class = SupplierSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.INVENTORY_MANAGER, Role.PHARMACIST, Role.ACCOUNTANT)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.INVENTORY_MANAGER)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)


class SupplierDetailAPIView(ModelDetailAPIView):
    model = models.Supplier
    serializer_class = SupplierSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.INVENTORY_MANAGER, Role.PHARMACIST, Role.ACCOUNTANT)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.INVENTORY_MANAGER)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)


class InventoryItemCollectionAPIView(ModelCollectionAPIView):
    model = models.InventoryItem
    serializer_class = InventoryItemSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.INVENTORY_MANAGER, Role.PHARMACIST, Role.NURSE, Role.ACCOUNTANT)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.INVENTORY_MANAGER)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)


class InventoryItemDetailAPIView(ModelDetailAPIView):
    model = models.InventoryItem
    serializer_class = InventoryItemSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.INVENTORY_MANAGER, Role.PHARMACIST, Role.NURSE, Role.ACCOUNTANT)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.INVENTORY_MANAGER)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)


class StockTransactionCollectionAPIView(ModelCollectionAPIView):
    model = models.StockTransaction
    serializer_class = StockTransactionSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.INVENTORY_MANAGER, Role.PHARMACIST, Role.NURSE, Role.ACCOUNTANT)
    write_roles = ()
    delete_roles = ()
    http_method_names = ["get", "head", "options"]


class StockTransactionDetailAPIView(ModelDetailAPIView):
    model = models.StockTransaction
    serializer_class = StockTransactionSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.INVENTORY_MANAGER, Role.PHARMACIST, Role.NURSE, Role.ACCOUNTANT)
    write_roles = ()
    delete_roles = ()
    http_method_names = ["get", "head", "options"]


class StockTransferCollectionAPIView(ModelCollectionAPIView):
    model = models.StockTransfer
    serializer_class = StockTransferSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.INVENTORY_MANAGER, Role.PHARMACIST, Role.NURSE, Role.ACCOUNTANT)
    write_roles = ()
    delete_roles = ()
    http_method_names = ["get", "head", "options"]


class StockTransferDetailAPIView(ModelDetailAPIView):
    model = models.StockTransfer
    serializer_class = StockTransferSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.INVENTORY_MANAGER, Role.PHARMACIST, Role.NURSE, Role.ACCOUNTANT)
    write_roles = ()
    delete_roles = ()
    http_method_names = ["get", "head", "options"]


class PurchaseOrderCollectionAPIView(ModelCollectionAPIView):
    model = models.PurchaseOrder
    serializer_class = PurchaseOrderSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.INVENTORY_MANAGER, Role.PHARMACIST, Role.NURSE, Role.ACCOUNTANT)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.INVENTORY_MANAGER)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)


class PurchaseOrderDetailAPIView(ModelDetailAPIView):
    model = models.PurchaseOrder
    serializer_class = PurchaseOrderSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.INVENTORY_MANAGER, Role.PHARMACIST, Role.NURSE, Role.ACCOUNTANT)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.INVENTORY_MANAGER)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)


class PurchaseOrderItemCollectionAPIView(ModelCollectionAPIView):
    model = models.PurchaseOrderItem
    serializer_class = PurchaseOrderItemSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.INVENTORY_MANAGER, Role.PHARMACIST, Role.NURSE, Role.ACCOUNTANT)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.INVENTORY_MANAGER)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)


class PurchaseOrderItemDetailAPIView(ModelDetailAPIView):
    model = models.PurchaseOrderItem
    serializer_class = PurchaseOrderItemSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.INVENTORY_MANAGER, Role.PHARMACIST, Role.NURSE, Role.ACCOUNTANT)
    write_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.INVENTORY_MANAGER)
    delete_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN)


class GoodsReceiptCollectionAPIView(ModelCollectionAPIView):
    model = models.GoodsReceipt
    serializer_class = GoodsReceiptSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.INVENTORY_MANAGER, Role.PHARMACIST, Role.NURSE, Role.ACCOUNTANT)
    write_roles = ()
    delete_roles = ()
    http_method_names = ["get", "head", "options"]


class GoodsReceiptDetailAPIView(ModelDetailAPIView):
    model = models.GoodsReceipt
    serializer_class = GoodsReceiptSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.INVENTORY_MANAGER, Role.PHARMACIST, Role.NURSE, Role.ACCOUNTANT)
    write_roles = ()
    delete_roles = ()
    http_method_names = ["get", "head", "options"]


class GoodsReceiptItemCollectionAPIView(ModelCollectionAPIView):
    model = models.GoodsReceiptItem
    serializer_class = GoodsReceiptItemSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.INVENTORY_MANAGER, Role.PHARMACIST, Role.NURSE, Role.ACCOUNTANT)
    write_roles = ()
    delete_roles = ()
    http_method_names = ["get", "head", "options"]


class GoodsReceiptItemDetailAPIView(ModelDetailAPIView):
    model = models.GoodsReceiptItem
    serializer_class = GoodsReceiptItemSerializer
    read_roles = (Role.SUPER_ADMIN, Role.HOSPITAL_ADMIN, Role.INVENTORY_MANAGER, Role.PHARMACIST, Role.NURSE, Role.ACCOUNTANT)
    write_roles = ()
    delete_roles = ()
    http_method_names = ["get", "head", "options"]
