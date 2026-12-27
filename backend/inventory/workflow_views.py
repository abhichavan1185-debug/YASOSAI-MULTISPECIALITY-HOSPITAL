from rest_framework import serializers
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.roles import Role
from core.audit import AuditService
from core.permissions import RoleAccessPermission

from .models import InventoryItem, PurchaseOrder, StockTransaction
from .serializers import GoodsReceiptSerializer, InventoryItemSerializer, StockTransactionSerializer, StockTransferSerializer
from .services import InventoryService


class InventoryWriteBase(APIView):
    permission_classes = [IsAuthenticated, RoleAccessPermission]
    write_roles = Role.ADMINS + (Role.INVENTORY_MANAGER,)
    read_roles = Role.ADMINS + (Role.INVENTORY_MANAGER, Role.PHARMACIST, Role.NURSE, Role.ACCOUNTANT)

    @staticmethod
    def item_or_400(pk):
        if not InventoryItem.objects.filter(pk=pk).exists():
            raise serializers.ValidationError({"item": "Unknown inventory item."})
        return pk


class StockMovementAPIView(InventoryWriteBase):
    def post(self, request):
        d = request.data
        txn_type = d.get("txn_type")
        if txn_type not in ("in", "out", "adjust"):
            raise serializers.ValidationError({"txn_type": "Must be in, out or adjust."})
        try:
            qty = int(d.get("quantity"))
        except (TypeError, ValueError):
            raise serializers.ValidationError({"quantity": "A whole number is required."})
        txn, item = InventoryService.move(self.item_or_400(d.get("item")), txn_type, qty, request.user, d.get("reference", ""), d.get("remarks", ""))
        AuditService.log(request, "stock_move", "InventoryItem", item.pk, detail={"type": txn_type, "qty": qty})
        return Response({"transaction": StockTransactionSerializer(txn, context={"request": request}).data,
                         "item": InventoryItemSerializer(item, context={"request": request}).data}, status=201)


class StockTransferAPIView(InventoryWriteBase):
    def post(self, request):
        d = request.data
        try:
            qty = int(d.get("quantity"))
        except (TypeError, ValueError):
            raise serializers.ValidationError({"quantity": "A whole number is required."})
        tr = InventoryService.transfer(self.item_or_400(d.get("item")), qty, d.get("from_location", ""), d.get("to_location", ""), request.user, d.get("remarks", ""))
        return Response(StockTransferSerializer(tr, context={"request": request}).data, status=201)


class PurchaseOrderStatusAPIView(InventoryWriteBase):
    TRANSITIONS = {"draft": {"ordered", "cancelled"}, "ordered": {"cancelled"}}

    def post(self, request, pk):
        try:
            po = PurchaseOrder.objects.get(pk=pk)
        except PurchaseOrder.DoesNotExist:
            raise serializers.ValidationError("Unknown purchase order.")
        target = request.data.get("status")
        if target not in self.TRANSITIONS.get(po.status, set()):
            raise serializers.ValidationError(f"Cannot move a {po.status} purchase order to {target}.")
        if target == "ordered" and not po.items.exists():
            raise serializers.ValidationError("Add items before placing the order.")
        po.status = target
        po.save(update_fields=["status", "updated_at"])
        return Response({"id": po.pk, "po_number": po.po_number, "status": po.status})


class GoodsReceiveAPIView(InventoryWriteBase):
    def post(self, request, pk):
        receipt = InventoryService.receive(pk, request.data.get("lines") or [], request.user, request.data.get("invoice_reference", ""), request.data.get("notes", ""))
        AuditService.log(request, "goods_receipt", "PurchaseOrder", pk)
        return Response(GoodsReceiptSerializer(receipt, context={"request": request}).data, status=201)


class InventoryAlertsAPIView(InventoryWriteBase):
    def get(self, request):
        return Response(InventoryService.alerts(int(request.query_params.get("expiry_days", 60))))
