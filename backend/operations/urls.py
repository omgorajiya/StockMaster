from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    ReceiptViewSet,
    DeliveryOrderViewSet,
    InternalTransferViewSet,
    StockAdjustmentViewSet,
    StockLedgerViewSet
)

router = DefaultRouter()
router.register(r'receipts', ReceiptViewSet)
router.register(r'deliveries', DeliveryOrderViewSet)
router.register(r'transfers', InternalTransferViewSet)
router.register(r'adjustments', StockAdjustmentViewSet)
router.register(r'ledger', StockLedgerViewSet, basename='ledger')

urlpatterns = [
    path('', include(router.urls)),
]

