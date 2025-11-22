from rest_framework import viewsets, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend
from django.utils import timezone
from .models import (
    Receipt, ReceiptItem,
    DeliveryOrder, DeliveryItem,
    InternalTransfer, TransferItem,
    StockAdjustment, AdjustmentItem,
    StockLedger
)
from .serializers import (
    ReceiptSerializer, ReceiptCreateSerializer,
    DeliveryOrderSerializer, DeliveryOrderCreateSerializer,
    InternalTransferSerializer, InternalTransferCreateSerializer,
    StockAdjustmentSerializer, StockAdjustmentCreateSerializer,
    StockLedgerSerializer
)
from products.models import StockItem


class ReceiptViewSet(viewsets.ModelViewSet):
    """Receipt CRUD operations"""
    queryset = Receipt.objects.select_related('warehouse', 'created_by').prefetch_related('items__product')
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['status', 'warehouse', 'created_by']
    search_fields = ['document_number', 'supplier']
    ordering_fields = ['created_at', 'document_number']

    def get_serializer_class(self):
        if self.action in ['create', 'update', 'partial_update']:
            return ReceiptCreateSerializer
        return ReceiptSerializer

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)

    @action(detail=True, methods=['post'])
    def validate(self, request, pk=None):
        """Validate and complete receipt"""
        receipt = self.get_object()
        success, message = receipt.validate_and_complete()
        
        if success:
            # Create ledger entries
            for item in receipt.items.all():
                stock_item = StockItem.objects.get(
                    product=item.product,
                    warehouse=receipt.warehouse
                )
                StockLedger.objects.create(
                    product=item.product,
                    warehouse=receipt.warehouse,
                    transaction_type='receipt',
                    document_number=receipt.document_number,
                    quantity=item.quantity_received,
                    balance_after=stock_item.quantity,
                    reference=receipt.supplier,
                    created_by=request.user
                )
        
        return Response({
            'success': success,
            'message': message
        }, status=status.HTTP_200_OK if success else status.HTTP_400_BAD_REQUEST)


class DeliveryOrderViewSet(viewsets.ModelViewSet):
    """Delivery Order CRUD operations"""
    queryset = DeliveryOrder.objects.select_related('warehouse', 'created_by').prefetch_related('items__product')
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['status', 'warehouse', 'created_by']
    search_fields = ['document_number', 'customer']
    ordering_fields = ['created_at', 'document_number']

    def get_serializer_class(self):
        if self.action in ['create', 'update', 'partial_update']:
            return DeliveryOrderCreateSerializer
        return DeliveryOrderSerializer

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)

    @action(detail=True, methods=['post'])
    def validate(self, request, pk=None):
        """Validate and complete delivery"""
        delivery = self.get_object()
        success, message = delivery.validate_and_complete()
        
        if success:
            # Create ledger entries
            for item in delivery.items.all():
                stock_item = StockItem.objects.get(
                    product=item.product,
                    warehouse=delivery.warehouse
                )
                StockLedger.objects.create(
                    product=item.product,
                    warehouse=delivery.warehouse,
                    transaction_type='delivery',
                    document_number=delivery.document_number,
                    quantity=-item.quantity,
                    balance_after=stock_item.quantity,
                    reference=delivery.customer,
                    created_by=request.user
                )
        
        return Response({
            'success': success,
            'message': message
        }, status=status.HTTP_200_OK if success else status.HTTP_400_BAD_REQUEST)


class InternalTransferViewSet(viewsets.ModelViewSet):
    """Internal Transfer CRUD operations"""
    queryset = InternalTransfer.objects.select_related('warehouse', 'to_warehouse', 'created_by').prefetch_related('items__product')
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['status', 'warehouse', 'to_warehouse', 'created_by']
    search_fields = ['document_number']
    ordering_fields = ['created_at', 'document_number']

    def get_serializer_class(self):
        if self.action in ['create', 'update', 'partial_update']:
            return InternalTransferCreateSerializer
        return InternalTransferSerializer

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)

    @action(detail=True, methods=['post'])
    def validate(self, request, pk=None):
        """Validate and complete transfer"""
        transfer = self.get_object()
        success, message = transfer.validate_and_complete()
        
        if success:
            # Create ledger entries
            for item in transfer.items.all():
                # Outgoing entry
                from_stock = StockItem.objects.get(
                    product=item.product,
                    warehouse=transfer.warehouse
                )
                StockLedger.objects.create(
                    product=item.product,
                    warehouse=transfer.warehouse,
                    transaction_type='transfer_out',
                    document_number=transfer.document_number,
                    quantity=-item.quantity,
                    balance_after=from_stock.quantity,
                    reference=f"To {transfer.to_warehouse.name}",
                    created_by=request.user
                )
                
                # Incoming entry
                to_stock = StockItem.objects.get(
                    product=item.product,
                    warehouse=transfer.to_warehouse
                )
                StockLedger.objects.create(
                    product=item.product,
                    warehouse=transfer.to_warehouse,
                    transaction_type='transfer_in',
                    document_number=transfer.document_number,
                    quantity=item.quantity,
                    balance_after=to_stock.quantity,
                    reference=f"From {transfer.warehouse.name}",
                    created_by=request.user
                )
        
        return Response({
            'success': success,
            'message': message
        }, status=status.HTTP_200_OK if success else status.HTTP_400_BAD_REQUEST)


class StockAdjustmentViewSet(viewsets.ModelViewSet):
    """Stock Adjustment CRUD operations"""
    queryset = StockAdjustment.objects.select_related('warehouse', 'created_by').prefetch_related('items__product')
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['status', 'warehouse', 'adjustment_type', 'created_by']
    search_fields = ['document_number', 'reason']
    ordering_fields = ['created_at', 'document_number']

    def get_serializer_class(self):
        if self.action in ['create', 'update', 'partial_update']:
            return StockAdjustmentCreateSerializer
        return StockAdjustmentSerializer

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)

    @action(detail=True, methods=['post'])
    def validate(self, request, pk=None):
        """Validate and complete adjustment"""
        adjustment = self.get_object()
        success, message = adjustment.validate_and_complete()
        
        if success:
            # Create ledger entries
            for item in adjustment.items.all():
                stock_item = StockItem.objects.get(
                    product=item.product,
                    warehouse=adjustment.warehouse
                )
                quantity = item.adjustment_quantity
                if adjustment.adjustment_type == 'decrease':
                    quantity = -quantity
                elif adjustment.adjustment_type == 'set':
                    quantity = item.adjustment_quantity - item.current_quantity
                
                StockLedger.objects.create(
                    product=item.product,
                    warehouse=adjustment.warehouse,
                    transaction_type='adjustment',
                    document_number=adjustment.document_number,
                    quantity=quantity,
                    balance_after=stock_item.quantity,
                    reference=adjustment.reason,
                    created_by=request.user
                )
        
        return Response({
            'success': success,
            'message': message
        }, status=status.HTTP_200_OK if success else status.HTTP_400_BAD_REQUEST)


class StockLedgerViewSet(viewsets.ReadOnlyModelViewSet):
    """Stock Ledger - Read-only audit trail"""
    queryset = StockLedger.objects.select_related('product', 'warehouse', 'created_by')
    serializer_class = StockLedgerSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['product', 'warehouse', 'transaction_type', 'document_number']
    search_fields = ['product__name', 'product__sku', 'document_number']
    ordering_fields = ['created_at']

