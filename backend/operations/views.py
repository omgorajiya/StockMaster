from rest_framework import viewsets, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend
from django.utils import timezone
from .models import (
    Receipt, ReceiptItem,
    DeliveryOrder, DeliveryItem,
    ReturnOrder, ReturnItem,
    InternalTransfer, TransferItem,
    StockAdjustment, AdjustmentItem,
    StockLedger,
    CycleCountTask, CycleCountItem,
    PickWave, Approval, DocumentComment, DocumentAttachment, SavedView,
)
from .serializers import (
    ReceiptSerializer, ReceiptCreateSerializer,
    DeliveryOrderSerializer, DeliveryOrderCreateSerializer,
    ReturnOrderSerializer, ReturnOrderCreateSerializer,
    InternalTransferSerializer, InternalTransferCreateSerializer,
    StockAdjustmentSerializer, StockAdjustmentCreateSerializer,
    StockLedgerSerializer,
    CycleCountTaskSerializer, CycleCountTaskCreateSerializer,
    PickWaveSerializer, PickWaveCreateSerializer,
    ApprovalSerializer,
    DocumentCommentSerializer,
    DocumentAttachmentSerializer,
    SavedViewSerializer,
)
from products.models import StockItem, BinStockItem, BinLocation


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
                    bin=item.bin,
                    transaction_type='receipt',
                    document_number=receipt.document_number,
                    quantity=item.quantity_received,
                    balance_after=stock_item.quantity,
                    reference=receipt.supplier,
                    created_by=request.user,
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
                    bin=item.bin,
                    transaction_type='delivery',
                    document_number=delivery.document_number,
                    quantity=-item.quantity,
                    balance_after=stock_item.quantity,
                    reference=delivery.customer,
                    created_by=request.user,
                )
        
        return Response({
            'success': success,
            'message': message
        }, status=status.HTTP_200_OK if success else status.HTTP_400_BAD_REQUEST)


class ReturnOrderViewSet(viewsets.ModelViewSet):
    """Customer returns (RMA) management"""
    queryset = ReturnOrder.objects.select_related('warehouse', 'created_by', 'delivery_order').prefetch_related('items__product')
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['status', 'warehouse', 'created_by', 'delivery_order']
    search_fields = ['document_number']
    ordering_fields = ['created_at', 'document_number']

    def get_serializer_class(self):
        if self.action in ['create', 'update', 'partial_update']:
            return ReturnOrderCreateSerializer
        return ReturnOrderSerializer

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)

    @action(detail=True, methods=['post'])
    def validate(self, request, pk=None):
        """Validate and complete return, writing ledger entries.

        Stock is always adjusted in the same warehouse chosen by
        `ReturnOrder._get_target_warehouse_for_stock`, so the ledger reflects
        the actual location (quarantine or original).
        """
        from products.models import Warehouse as ProductWarehouse
        from decimal import Decimal

        return_order = self.get_object()
        success, message = return_order.validate_and_complete()

        if success:
            # Resolve the effective warehouse used for stock movements.
            quarantine = ProductWarehouse.objects.filter(is_active=True, is_quarantine=True).first()
            target_warehouse = quarantine or return_order.warehouse

            # Create ledger entries. For restock/repair, quantity is positive; for scrap, we log zero-movement.
            for item in return_order.items.all():
                quantity = item.quantity if return_order.disposition in ['restock', 'repair'] else Decimal('0.00')

                # Get current stock balance after the operation for audit.
                try:
                    stock_item = StockItem.objects.get(
                        product=item.product,
                        warehouse=target_warehouse,
                    )
                    balance_after = stock_item.quantity
                except StockItem.DoesNotExist:
                    balance_after = Decimal('0.00')

                StockLedger.objects.create(
                    product=item.product,
                    warehouse=target_warehouse,
                    bin=None,
                    transaction_type='return',
                    document_number=return_order.document_number,
                    quantity=quantity,
                    balance_after=balance_after,
                    reference=f"Disposition: {return_order.disposition}; Reason: {return_order.reason}",
                    created_by=request.user,
                )

        return Response(
            {'success': success, 'message': message},
            status=status.HTTP_200_OK if success else status.HTTP_400_BAD_REQUEST,
        )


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
                    bin=None,
                    transaction_type='transfer_out',
                    document_number=transfer.document_number,
                    quantity=-item.quantity,
                    balance_after=from_stock.quantity,
                    reference=f"To {transfer.to_warehouse.name}",
                    created_by=request.user,
                )
                
                # Incoming entry
                to_stock = StockItem.objects.get(
                    product=item.product,
                    warehouse=transfer.to_warehouse
                )
                StockLedger.objects.create(
                    product=item.product,
                    warehouse=transfer.to_warehouse,
                    bin=item.bin,
                    transaction_type='transfer_in',
                    document_number=transfer.document_number,
                    quantity=item.quantity,
                    balance_after=to_stock.quantity,
                    reference=f"From {transfer.warehouse.name}",
                    created_by=request.user,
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
                    bin=None,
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


class CycleCountTaskViewSet(viewsets.ModelViewSet):
    """Cycle count task management"""
    queryset = CycleCountTask.objects.select_related('warehouse', 'created_by').prefetch_related('items__product')
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['status', 'warehouse', 'created_by', 'scheduled_date']
    search_fields = ['document_number']
    ordering_fields = ['scheduled_date', 'created_at']

    def get_serializer_class(self):
        if self.action in ['create', 'update', 'partial_update']:
            return CycleCountTaskCreateSerializer
        return CycleCountTaskSerializer

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)

    @action(detail=True, methods=['post'])
    def start(self, request, pk=None):
        """Mark cycle count as 'ready' so counting can begin."""
        task = self.get_object()
        if task.status not in ['draft', 'waiting']:
            return Response({'detail': 'Task cannot be started from current status.'}, status=status.HTTP_400_BAD_REQUEST)
        task.status = 'ready'
        task.save(update_fields=['status'])
        return Response({'success': True, 'status': task.status})

    @action(detail=True, methods=['post'])
    def update_counts(self, request, pk=None):
        """Update counted quantities for items in this cycle count."""
        task = self.get_object()
        if task.status != 'ready':
            return Response({'detail': "Task must be in 'ready' status to update counts."}, status=status.HTTP_400_BAD_REQUEST)

        items_data = request.data.get('items', [])
        if not isinstance(items_data, list):
            return Response({'detail': 'items must be a list of {id, counted_quantity}.'}, status=status.HTTP_400_BAD_REQUEST)

        item_map = {item.id: item for item in task.items.all()}

        from decimal import Decimal

        updated_count = 0
        for entry in items_data:
            item_id = entry.get('id')
            counted_qty = entry.get('counted_quantity')
            if item_id is None or counted_qty is None:
                continue

            try:
                item = item_map[int(item_id)]
            except (KeyError, ValueError, TypeError):
                continue

            try:
                item.counted_quantity = Decimal(str(counted_qty))
            except Exception:
                continue

            item.save(update_fields=['counted_quantity'])
            updated_count += 1

        return Response({'success': True, 'updated_items': updated_count})

    @action(detail=True, methods=['post'])
    def complete(self, request, pk=None):
        """Complete a cycle count and generate a stock adjustment if needed."""
        task = self.get_object()
        if task.status != 'ready':
            return Response({'detail': "Task must be in 'ready' status to complete."}, status=status.HTTP_400_BAD_REQUEST)

        # Build adjustment only for items where counted != expected
        variance_items = [item for item in task.items.all() if item.variance != 0]
        if not variance_items:
            task.status = 'done'
            task.completed_at = timezone.now()
            task.save(update_fields=['status', 'completed_at'])
            return Response({'success': True, 'message': 'Cycle count completed. No stock differences found.'})

        # Create StockAdjustment with type 'set' so quantities match counted values
        adjustment = StockAdjustment.objects.create(
            warehouse=task.warehouse,
            created_by=task.created_by,
            status='ready',
            reason=f'Cycle count {task.document_number}',
            adjustment_type='set',
            notes=task.notes,
        )

        for item in variance_items:
            # Determine current quantity from StockItem; fall back to expected_quantity if missing
            try:
                stock_item = StockItem.objects.get(product=item.product, warehouse=task.warehouse)
                current_qty = stock_item.quantity
            except StockItem.DoesNotExist:
                current_qty = item.expected_quantity

            AdjustmentItem.objects.create(
                adjustment=adjustment,
                product=item.product,
                current_quantity=current_qty,
                adjustment_quantity=item.counted_quantity,
                reason=f'Cycle count variance ({item.variance})',
            )

        # Apply adjustment and create ledger entries using existing logic pattern
        success, message = adjustment.validate_and_complete()

        if success:
            for adj_item in adjustment.items.all():
                stock_item = StockItem.objects.get(
                    product=adj_item.product,
                    warehouse=adjustment.warehouse,
                )
                quantity = adj_item.adjustment_quantity
                if adjustment.adjustment_type == 'decrease':
                    quantity = -quantity
                elif adjustment.adjustment_type == 'set':
                    quantity = adj_item.adjustment_quantity - adj_item.current_quantity

                StockLedger.objects.create(
                    product=adj_item.product,
                    warehouse=adjustment.warehouse,
                    bin=None,
                    transaction_type='adjustment',
                    document_number=adjustment.document_number,
                    quantity=quantity,
                    balance_after=stock_item.quantity,
                    reference=adjustment.reason,
                    created_by=request.user,
                )

            task.status = 'done'
            task.completed_at = timezone.now()
            task.generated_adjustment = adjustment
            task.save(update_fields=['status', 'completed_at', 'generated_adjustment'])

        return Response({
            'success': success,
            'message': message,
            'adjustment_id': adjustment.id,
            'adjustment_document_number': adjustment.document_number,
        }, status=status.HTTP_200_OK if success else status.HTTP_400_BAD_REQUEST)


# New ViewSets for the missing features

class PickWaveViewSet(viewsets.ModelViewSet):
    """Pick wave management for batch picking"""
    queryset = PickWave.objects.select_related('warehouse', 'created_by', 'assigned_picker').prefetch_related('delivery_orders')
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['status', 'warehouse', 'assigned_picker', 'created_by']
    search_fields = ['name']
    ordering_fields = ['created_at', 'name']

    def get_serializer_class(self):
        if self.action in ['create', 'update', 'partial_update']:
            return PickWaveCreateSerializer
        return PickWaveSerializer

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)

    @action(detail=True, methods=['post'])
    def start_picking(self, request, pk=None):
        """Start the picking process for this wave."""
        pick_wave = self.get_object()
        success, message = pick_wave.start_picking()
        if success:
            return Response({'success': True, 'message': message})
        return Response({'success': False, 'message': message}, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['post'])
    def complete_picking(self, request, pk=None):
        """Complete the picking process for this wave."""
        pick_wave = self.get_object()
        success, message = pick_wave.complete_picking()
        if success:
            return Response({'success': True, 'message': message})
        return Response({'success': False, 'message': message}, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['post'])
    def generate_wave(self, request, pk=None):
        """Generate a pick wave from delivery orders based on filters."""
        from .models import DeliveryOrder
        from django.db.models import Q
        
        # Get filter parameters from request
        warehouse_id = request.data.get('warehouse')
        date_from = request.data.get('date_from')
        date_to = request.data.get('date_to')
        status = request.data.get('status', 'ready')
        
        # Build query for delivery orders
        query = Q(status=status)
        if warehouse_id:
            query &= Q(warehouse_id=warehouse_id)
        if date_from:
            query &= Q(created_at__gte=date_from)
        if date_to:
            query &= Q(created_at__lte=date_to)
            
        # Get matching delivery orders
        delivery_orders = DeliveryOrder.objects.filter(query)
        
        if not delivery_orders.exists():
            return Response({'success': False, 'message': 'No matching delivery orders found'}, status=status.HTTP_400_BAD_REQUEST)
        
        # Create pick wave
        name = request.data.get('name', f'Wave {timezone.now().strftime("%Y-%m-%d %H:%M")}')
        warehouse = delivery_orders.first().warehouse
        
        pick_wave = PickWave.objects.create(
            name=name,
            warehouse=warehouse,
            created_by=request.user,
            status='planned'
        )
        
        # Assign delivery orders to the wave
        pick_wave.delivery_orders.set(delivery_orders)
        
        serializer = self.get_serializer(pick_wave)
        return Response({'success': True, 'pick_wave': serializer.data})


class ApprovalViewSet(viewsets.ModelViewSet):
    """Generic approval management"""
    queryset = Approval.objects.select_related('approver')
    serializer_class = ApprovalSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['document_type', 'document_id', 'approver']
    ordering_fields = ['approved_at']


class DocumentCommentViewSet(viewsets.ModelViewSet):
    """Generic document comments management"""
    queryset = DocumentComment.objects.select_related('author')
    serializer_class = DocumentCommentSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['document_type', 'document_id', 'author']
    ordering_fields = ['created_at']

    def perform_create(self, serializer):
        serializer.save(author=self.request.user)


class DocumentAttachmentViewSet(viewsets.ModelViewSet):
    """Generic document attachments management"""
    queryset = DocumentAttachment.objects.select_related('uploaded_by')
    serializer_class = DocumentAttachmentSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['document_type', 'document_id', 'uploaded_by']
    ordering_fields = ['uploaded_at']

    def perform_create(self, serializer):
        serializer.save(uploaded_by=self.request.user)


class SavedViewViewSet(viewsets.ModelViewSet):
    """Saved views/filters management"""
    queryset = SavedView.objects.select_related('user')
    serializer_class = SavedViewSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['user', 'page_key']
    ordering_fields = ['created_at', 'page_key']

    def get_queryset(self):
        # Users can only see their own saved views
        return self.queryset.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    @action(detail=False, methods=['get'])
    def by_page(self, request):
        """Get saved views for a specific page"""
        page_key = request.query_params.get('page_key')
        if not page_key:
            return Response({'detail': 'page_key parameter is required'}, status=status.HTTP_400_BAD_REQUEST)
        
        saved_views = self.get_queryset().filter(page_key=page_key)
        serializer = self.get_serializer(saved_views, many=True)
        return Response(serializer.data)
