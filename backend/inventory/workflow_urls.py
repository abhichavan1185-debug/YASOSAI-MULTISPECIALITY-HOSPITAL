from django.urls import path

from . import workflow_views

urlpatterns = [
    path("stock/move/", workflow_views.StockMovementAPIView.as_view(), name="stock-move"),
    path("stock/transfer/", workflow_views.StockTransferAPIView.as_view(), name="stock-transfer"),
    path("alerts/", workflow_views.InventoryAlertsAPIView.as_view(), name="alerts"),
    path("purchase-orders/<int:pk>/status/", workflow_views.PurchaseOrderStatusAPIView.as_view(), name="po-status"),
    path("purchase-orders/<int:pk>/receive/", workflow_views.GoodsReceiveAPIView.as_view(), name="po-receive"),
]
