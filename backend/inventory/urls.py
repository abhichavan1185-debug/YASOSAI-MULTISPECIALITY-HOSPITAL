from django.urls import path

from core.registry import ResourceRegistry

from . import views
from .workflow_urls import urlpatterns as workflow_urlpatterns

app_name = "inventory"

ResourceRegistry.register("inventory", "suppliers", views.SupplierCollectionAPIView)
ResourceRegistry.register("inventory", "inventory-items", views.InventoryItemCollectionAPIView)
ResourceRegistry.register("inventory", "stock-transactions", views.StockTransactionCollectionAPIView)
ResourceRegistry.register("inventory", "stock-transfers", views.StockTransferCollectionAPIView)
ResourceRegistry.register("inventory", "purchase-orders", views.PurchaseOrderCollectionAPIView)
ResourceRegistry.register("inventory", "purchase-order-items", views.PurchaseOrderItemCollectionAPIView)
ResourceRegistry.register("inventory", "goods-receipts", views.GoodsReceiptCollectionAPIView)
ResourceRegistry.register("inventory", "goods-receipt-items", views.GoodsReceiptItemCollectionAPIView)

urlpatterns = [
    path("suppliers/", views.SupplierCollectionAPIView.as_view(), name="suppliers"),
    path("suppliers/<int:pk>/", views.SupplierDetailAPIView.as_view(), name="suppliers-detail"),
    path("inventory-items/", views.InventoryItemCollectionAPIView.as_view(), name="inventory-items"),
    path("inventory-items/<int:pk>/", views.InventoryItemDetailAPIView.as_view(), name="inventory-items-detail"),
    path("stock-transactions/", views.StockTransactionCollectionAPIView.as_view(), name="stock-transactions"),
    path("stock-transactions/<int:pk>/", views.StockTransactionDetailAPIView.as_view(), name="stock-transactions-detail"),
    path("stock-transfers/", views.StockTransferCollectionAPIView.as_view(), name="stock-transfers"),
    path("stock-transfers/<int:pk>/", views.StockTransferDetailAPIView.as_view(), name="stock-transfers-detail"),
    path("purchase-orders/", views.PurchaseOrderCollectionAPIView.as_view(), name="purchase-orders"),
    path("purchase-orders/<int:pk>/", views.PurchaseOrderDetailAPIView.as_view(), name="purchase-orders-detail"),
    path("purchase-order-items/", views.PurchaseOrderItemCollectionAPIView.as_view(), name="purchase-order-items"),
    path("purchase-order-items/<int:pk>/", views.PurchaseOrderItemDetailAPIView.as_view(), name="purchase-order-items-detail"),
    path("goods-receipts/", views.GoodsReceiptCollectionAPIView.as_view(), name="goods-receipts"),
    path("goods-receipts/<int:pk>/", views.GoodsReceiptDetailAPIView.as_view(), name="goods-receipts-detail"),
    path("goods-receipt-items/", views.GoodsReceiptItemCollectionAPIView.as_view(), name="goods-receipt-items"),
    path("goods-receipt-items/<int:pk>/", views.GoodsReceiptItemDetailAPIView.as_view(), name="goods-receipt-items-detail"),
]
urlpatterns = workflow_urlpatterns + urlpatterns
