from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    CategoryViewSet, WarehouseViewSet, ProductViewSet, StockItemViewSet,
    SupplierViewSet, ProductSupplierViewSet, SupplierPerformanceViewSet
)

router = DefaultRouter()
router.register(r'categories', CategoryViewSet)
router.register(r'warehouses', WarehouseViewSet)
router.register(r'products', ProductViewSet)
router.register(r'stock-items', StockItemViewSet)
router.register(r'suppliers', SupplierViewSet)
router.register(r'product-suppliers', ProductSupplierViewSet)
router.register(r'supplier-performance', SupplierPerformanceViewSet)

urlpatterns = [
    path('', include(router.urls)),
]

