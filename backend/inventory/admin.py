from django.contrib import admin

from . import models


class SupplierAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'contact_person', 'phone', 'email', 'address')
    search_fields = ('name', 'contact_person', 'phone')
    list_filter = ('is_active',)


class InventoryItemAdmin(admin.ModelAdmin):
    list_display = ('id', 'code', 'name', 'category', 'unit', 'quantity_on_hand')
    search_fields = ('code', 'name', 'unit')
    list_filter = ('category', 'is_active')


class StockTransactionAdmin(admin.ModelAdmin):
    list_display = ('id', 'item', 'txn_type', 'quantity', 'reference', 'remarks')
    search_fields = ('reference', 'remarks')
    list_filter = ('txn_type',)


class StockTransferAdmin(admin.ModelAdmin):
    list_display = ('id', 'item', 'quantity', 'from_location', 'to_location', 'remarks')
    search_fields = ('from_location', 'to_location', 'remarks')


class PurchaseOrderAdmin(admin.ModelAdmin):
    list_display = ('id', 'po_number', 'supplier', 'status', 'order_date', 'expected_date')
    search_fields = ('po_number', 'notes')
    list_filter = ('status',)


class PurchaseOrderItemAdmin(admin.ModelAdmin):
    list_display = ('id', 'purchase_order', 'item', 'quantity', 'unit_cost', 'received_quantity')


class GoodsReceiptAdmin(admin.ModelAdmin):
    list_display = ('id', 'grn_number', 'purchase_order', 'received_on', 'invoice_reference', 'notes')
    search_fields = ('grn_number', 'invoice_reference', 'notes')


class GoodsReceiptItemAdmin(admin.ModelAdmin):
    list_display = ('id', 'receipt', 'po_item', 'quantity')


admin.site.register(models.Supplier, SupplierAdmin)
admin.site.register(models.InventoryItem, InventoryItemAdmin)
admin.site.register(models.StockTransaction, StockTransactionAdmin)
admin.site.register(models.StockTransfer, StockTransferAdmin)
admin.site.register(models.PurchaseOrder, PurchaseOrderAdmin)
admin.site.register(models.PurchaseOrderItem, PurchaseOrderItemAdmin)
admin.site.register(models.GoodsReceipt, GoodsReceiptAdmin)
admin.site.register(models.GoodsReceiptItem, GoodsReceiptItemAdmin)
