from django.db import transaction
from django.db.models import F
from django.utils import timezone
from rest_framework import serializers

from .models import GoodsReceipt, GoodsReceiptItem, InventoryItem, PurchaseOrder, PurchaseOrderItem, StockTransaction, StockTransfer


class InventoryService:
    @staticmethod
    def move(item_id, txn_type, quantity, user, reference="", remarks=""):
        if not quantity:
            raise serializers.ValidationError({"quantity": "Quantity is required."})
        if txn_type in ("in", "out") and quantity < 0:
            raise serializers.ValidationError({"quantity": "Quantity must be positive."})
        with transaction.atomic():
            item = InventoryItem.objects.select_for_update().get(pk=item_id)
            delta = quantity if txn_type == "in" else (-quantity if txn_type == "out" else quantity)
            if item.quantity_on_hand + delta < 0:
                raise serializers.ValidationError({"quantity": f"Only {item.quantity_on_hand} {item.unit} in stock."})
            item.quantity_on_hand = F("quantity_on_hand") + delta
            item.save(update_fields=["quantity_on_hand", "updated_at"])
            txn = StockTransaction.objects.create(item=item, txn_type=txn_type, quantity=abs(quantity) if txn_type != "adjust" else quantity,
                                                  reference=reference, remarks=remarks, performed_by=user)
            item.refresh_from_db()
        return txn, item

    @staticmethod
    def transfer(item_id, quantity, from_location, to_location, user, remarks=""):
        if quantity < 1:
            raise serializers.ValidationError({"quantity": "Quantity must be at least 1."})
        if from_location == to_location:
            raise serializers.ValidationError("Source and destination must differ.")
        with transaction.atomic():
            item = InventoryItem.objects.select_for_update().get(pk=item_id)
            if quantity > item.quantity_on_hand:
                raise serializers.ValidationError({"quantity": f"Only {item.quantity_on_hand} {item.unit} in stock."})
            tr = StockTransfer.objects.create(item=item, quantity=quantity, from_location=from_location, to_location=to_location,
                                              remarks=remarks, transferred_by=user)
            if quantity == item.quantity_on_hand or not item.location:
                item.location = to_location
                item.save(update_fields=["location", "updated_at"])
        return tr

    @staticmethod
    def receive(po_id, lines, user, invoice_reference="", notes=""):
        with transaction.atomic():
            po = PurchaseOrder.objects.select_for_update().get(pk=po_id)
            if po.status not in ("ordered", "partially_received"):
                raise serializers.ValidationError("Only ordered purchase orders can receive goods.")
            receipt = GoodsReceipt.objects.create(purchase_order=po, invoice_reference=invoice_reference, notes=notes, received_by=user)
            for line in lines:
                qty = int(line.get("quantity") or 0)
                poi = PurchaseOrderItem.objects.select_for_update().select_related("item").get(pk=line.get("po_item"), purchase_order=po)
                if qty < 1 or poi.received_quantity + qty > poi.quantity:
                    raise serializers.ValidationError(f"{poi.item.name}: can receive at most {poi.quantity - poi.received_quantity}.")
                GoodsReceiptItem.objects.create(receipt=receipt, po_item=poi, quantity=qty)
                poi.received_quantity += qty
                poi.save(update_fields=["received_quantity", "updated_at"])
                InventoryService.move(poi.item_id, "in", qty, user, reference=receipt.grn_number, remarks=f"Goods receipt for {po.po_number}")
            done = not po.items.filter(received_quantity__lt=F("quantity")).exists()
            po.status = "received" if done else "partially_received"
            po.save(update_fields=["status", "updated_at"])
        return receipt

    @staticmethod
    def alerts(days=60):
        from datetime import timedelta
        today = timezone.localdate()
        low = InventoryItem.objects.filter(is_active=True, quantity_on_hand__lte=F("reorder_level"))
        exp = InventoryItem.objects.filter(is_active=True, expiry_date__isnull=False, expiry_date__lte=today + timedelta(days=days))
        return {
            "reorder": [{"id": i.pk, "item": i.name, "code": i.code, "on_hand": i.quantity_on_hand, "reorder_level": i.reorder_level} for i in low],
            "expiring": [{"id": i.pk, "item": i.name, "expiry_date": i.expiry_date.isoformat(), "expired": i.expiry_date <= today} for i in exp],
        }
