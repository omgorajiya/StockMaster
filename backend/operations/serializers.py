from rest_framework import serializers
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
from products.serializers import ProductSerializer, WarehouseSerializer


class ReceiptItemSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source='product.name', read_only=True)
    product_sku = serializers.CharField(source='product.sku', read_only=True)
    bin_code = serializers.CharField(source='bin.code', read_only=True)

    class Meta:
        model = ReceiptItem
        fields = '__all__'


class ReceiptSerializer(serializers.ModelSerializer):
    items = ReceiptItemSerializer(many=True, read_only=True)
    warehouse_name = serializers.CharField(source='warehouse.name', read_only=True)
    created_by_name = serializers.CharField(source='created_by.email', read_only=True)

    class Meta:
        model = Receipt
        fields = '__all__'
        read_only_fields = ('document_number', 'created_at', 'updated_at', 'completed_at')


class ReceiptCreateSerializer(serializers.ModelSerializer):
    items = ReceiptItemSerializer(many=True)

    class Meta:
        model = Receipt
        fields = '__all__'
        read_only_fields = ('document_number', 'created_by', 'created_at', 'updated_at', 'completed_at')

    def create(self, validated_data):
        from products.models import Product

        items_data = validated_data.pop('items')
        receipt = Receipt.objects.create(**validated_data)

        for item_data in items_data:
            # Auto-assign bin using the product's default_bin when the client
            # did not specify a bin and the default bin belongs to the same
            # warehouse. This keeps existing explicit bin behaviour intact
            # while enabling a simple put-away strategy.
            if not item_data.get('bin'):
                product = item_data.get('product')
                if isinstance(product, Product):
                    default_bin = getattr(product, 'default_bin', None)
                else:
                    try:
                        product_obj = Product.objects.get(pk=product)
                        default_bin = getattr(product_obj, 'default_bin', None)
                    except Product.DoesNotExist:
                        default_bin = None

                if default_bin and default_bin.warehouse_id == receipt.warehouse_id:
                    item_data['bin'] = default_bin

            ReceiptItem.objects.create(receipt=receipt, **item_data)

        return receipt


class DeliveryItemSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source='product.name', read_only=True)
    product_sku = serializers.CharField(source='product.sku', read_only=True)
    bin_code = serializers.CharField(source='bin.code', read_only=True)

    class Meta:
        model = DeliveryItem
        fields = '__all__'


class ReturnItemSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source='product.name', read_only=True)
    product_sku = serializers.CharField(source='product.sku', read_only=True)

    class Meta:
        model = ReturnItem
        fields = '__all__'


class ReturnOrderSerializer(serializers.ModelSerializer):
    items = ReturnItemSerializer(many=True, read_only=True)
    warehouse_name = serializers.CharField(source='warehouse.name', read_only=True)
    created_by_name = serializers.CharField(source='created_by.email', read_only=True)
    delivery_document_number = serializers.CharField(
        source='delivery_order.document_number', read_only=True, allow_null=True
    )

    class Meta:
        model = ReturnOrder
        fields = '__all__'
        read_only_fields = ('document_number', 'created_at', 'updated_at', 'completed_at')


class ReturnOrderCreateSerializer(serializers.ModelSerializer):
    items = ReturnItemSerializer(many=True)

    class Meta:
        model = ReturnOrder
        fields = '__all__'
        read_only_fields = ('document_number', 'created_by', 'created_at', 'updated_at', 'completed_at')

    def create(self, validated_data):
        items_data = validated_data.pop('items')
        return_order = ReturnOrder.objects.create(**validated_data)
        for item_data in items_data:
            ReturnItem.objects.create(return_order=return_order, **item_data)
        return return_order


class DeliveryOrderSerializer(serializers.ModelSerializer):
    items = DeliveryItemSerializer(many=True, read_only=True)
    warehouse_name = serializers.CharField(source='warehouse.name', read_only=True)
    created_by_name = serializers.CharField(source='created_by.email', read_only=True)

    class Meta:
        model = DeliveryOrder
        fields = '__all__'
        read_only_fields = ('document_number', 'created_at', 'updated_at', 'completed_at')


class DeliveryOrderCreateSerializer(serializers.ModelSerializer):
    items = DeliveryItemSerializer(many=True)

    class Meta:
        model = DeliveryOrder
        fields = '__all__'
        read_only_fields = ('document_number', 'created_by', 'created_at', 'updated_at', 'completed_at')

    def create(self, validated_data):
        items_data = validated_data.pop('items')
        delivery = DeliveryOrder.objects.create(**validated_data)
        for item_data in items_data:
            DeliveryItem.objects.create(delivery=delivery, **item_data)
        return delivery


class TransferItemSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source='product.name', read_only=True)
    product_sku = serializers.CharField(source='product.sku', read_only=True)
    bin_code = serializers.CharField(source='bin.code', read_only=True)

    class Meta:
        model = TransferItem
        fields = '__all__'


class InternalTransferSerializer(serializers.ModelSerializer):
    items = TransferItemSerializer(many=True, read_only=True)
    warehouse_name = serializers.CharField(source='warehouse.name', read_only=True)
    to_warehouse_name = serializers.CharField(source='to_warehouse.name', read_only=True)
    created_by_name = serializers.CharField(source='created_by.email', read_only=True)

    class Meta:
        model = InternalTransfer
        fields = '__all__'
        read_only_fields = ('document_number', 'created_at', 'updated_at', 'completed_at')


class InternalTransferCreateSerializer(serializers.ModelSerializer):
    items = TransferItemSerializer(many=True)

    class Meta:
        model = InternalTransfer
        fields = '__all__'
        read_only_fields = ('document_number', 'created_by', 'created_at', 'updated_at', 'completed_at')

    def create(self, validated_data):
        items_data = validated_data.pop('items')
        transfer = InternalTransfer.objects.create(**validated_data)
        for item_data in items_data:
            TransferItem.objects.create(transfer=transfer, **item_data)
        return transfer


class AdjustmentItemSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source='product.name', read_only=True)
    product_sku = serializers.CharField(source='product.sku', read_only=True)

    class Meta:
        model = AdjustmentItem
        fields = '__all__'


class StockAdjustmentSerializer(serializers.ModelSerializer):
    items = AdjustmentItemSerializer(many=True, read_only=True)
    warehouse_name = serializers.CharField(source='warehouse.name', read_only=True)
    created_by_name = serializers.CharField(source='created_by.email', read_only=True)

    class Meta:
        model = StockAdjustment
        fields = '__all__'
        read_only_fields = ('document_number', 'created_at', 'updated_at', 'completed_at')


class StockAdjustmentCreateSerializer(serializers.ModelSerializer):
    items = AdjustmentItemSerializer(many=True)

    class Meta:
        model = StockAdjustment
        fields = '__all__'
        read_only_fields = ('document_number', 'created_by', 'created_at', 'updated_at', 'completed_at')

    def create(self, validated_data):
        items_data = validated_data.pop('items')
        adjustment = StockAdjustment.objects.create(**validated_data)
        for item_data in items_data:
            AdjustmentItem.objects.create(adjustment=adjustment, **item_data)
        return adjustment


class StockLedgerSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source='product.name', read_only=True)
    product_sku = serializers.CharField(source='product.sku', read_only=True)
    warehouse_name = serializers.CharField(source='warehouse.name', read_only=True)
    bin_code = serializers.CharField(source='bin.code', read_only=True)
    created_by_name = serializers.CharField(source='created_by.email', read_only=True)

    class Meta:
        model = StockLedger
        fields = '__all__'


class CycleCountItemSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source='product.name', read_only=True)
    product_sku = serializers.CharField(source='product.sku', read_only=True)
    variance = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)

    class Meta:
        model = CycleCountItem
        fields = '__all__'


class CycleCountTaskSerializer(serializers.ModelSerializer):
    items = CycleCountItemSerializer(many=True, read_only=True)
    warehouse_name = serializers.CharField(source='warehouse.name', read_only=True)
    created_by_name = serializers.CharField(source='created_by.email', read_only=True)

    class Meta:
        model = CycleCountTask
        fields = '__all__'
        read_only_fields = ('document_number', 'created_at', 'updated_at', 'completed_at', 'generated_adjustment')


class CycleCountTaskCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating/updating cycle count tasks with items.

    By default the client sends an explicit list of product IDs. When
    `method="abc"` and the list is empty or omitted, the backend will
    automatically select high-value products using a simple ABC-style
    ranking so users can quickly schedule strategic cycle counts.
    """

    items = serializers.ListField(
        child=serializers.IntegerField(),
        write_only=True,
        required=False,
        allow_empty=True,
        help_text="List of product IDs to include in this cycle count. When using method='abc', this may be omitted to auto-select high-value products.",
    )

    class Meta:
        model = CycleCountTask
        fields = (
            'id', 'document_number', 'status', 'warehouse', 'scheduled_date',
            'method', 'notes', 'items',
        )
        read_only_fields = ('document_number',)

    def _get_abc_product_ids_for_warehouse(self, warehouse):
        """Select a focused set of high-value products for ABC cycle counts.

        This mirrors the ABC logic in the dashboard at a high level but keeps
        the implementation local to avoid tight coupling between apps.
        """
        from decimal import Decimal
        from django.db.models import Sum, Avg
        from products.models import Product, StockItem
        from operations.models import ReceiptItem

        # Aggregate stock quantities for this warehouse only.
        stock_by_product = (
            StockItem.objects.filter(warehouse=warehouse)
            .values('product')
            .annotate(total_quantity=Sum('quantity'))
        )
        stock_dict = {row['product']: row['total_quantity'] or 0 for row in stock_by_product}

        if not stock_dict:
            return []

        products = Product.objects.filter(id__in=stock_dict.keys(), is_active=True)

        product_values = []
        for product in products:
            total_stock = stock_dict.get(product.id, 0) or 0
            if total_stock == 0:
                continue

            avg_price = (
                ReceiptItem.objects.filter(product=product)
                .aggregate(avg=Avg('unit_price'))['avg']
                or Decimal('0.00')
            )
            total_value = Decimal(total_stock) * Decimal(avg_price)
            product_values.append((product.id, total_value))

        if not product_values:
            return []

        # Sort by inventory value descending and take top 20% as "A" class.
        product_values.sort(key=lambda x: x[1], reverse=True)
        top_count = max(1, int(len(product_values) * 0.2))
        top_ids = [pid for pid, _ in product_values[:top_count]]
        return top_ids

    def create(self, validated_data):
        from products.models import StockItem
        from decimal import Decimal

        # Pop items list (may be missing or empty when using ABC mode).
        product_ids = validated_data.pop('items', []) or []
        method = validated_data.get('method', 'full')

        # If ABC-based method is selected and no explicit products were
        # provided, auto-select a focused set of high-value products for the
        # chosen warehouse.
        warehouse = validated_data.get('warehouse')
        if method == 'abc' and not product_ids and warehouse is not None:
            product_ids = self._get_abc_product_ids_for_warehouse(warehouse)

        request = self.context.get('request')
        user = getattr(request, 'user', None)

        task = CycleCountTask.objects.create(created_by=user, **validated_data)

        if not product_ids:
            # No products to count – create an empty task that can be edited
            # later from the UI.
            return task

        stock_qs = StockItem.objects.filter(
            warehouse=task.warehouse,
            product_id__in=product_ids,
        )
        stock_map = {s.product_id: s.quantity for s in stock_qs}

        for product_id in product_ids:
            expected_qty = stock_map.get(product_id, Decimal('0.00'))
            CycleCountItem.objects.create(
                task=task,
                product_id=product_id,
                expected_quantity=expected_qty,
                counted_quantity=expected_qty,
            )

        return task


# New serializers for the missing features

class PickWaveSerializer(serializers.ModelSerializer):
    warehouse_name = serializers.CharField(source='warehouse.name', read_only=True)
    created_by_name = serializers.CharField(source='created_by.email', read_only=True)
    assigned_picker_name = serializers.CharField(source='assigned_picker.email', read_only=True, allow_null=True)
    delivery_order_count = serializers.SerializerMethodField()
    
    class Meta:
        model = PickWave
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at', 'completed_at')
    
    def get_delivery_order_count(self, obj):
        return obj.delivery_orders.count()


class PickWaveCreateSerializer(serializers.ModelSerializer):
    delivery_orders = serializers.ListField(
        child=serializers.IntegerField(),
        write_only=True,
        required=False
    )
    
    class Meta:
        model = PickWave
        fields = '__all__'
        read_only_fields = ('created_by', 'created_at', 'updated_at', 'completed_at')
    
    def create(self, validated_data):
        delivery_order_ids = validated_data.pop('delivery_orders', [])
        request = self.context.get('request')
        user = getattr(request, 'user', None)
        
        pick_wave = PickWave.objects.create(created_by=user, **validated_data)
        
        if delivery_order_ids:
            from .models import DeliveryOrder
            delivery_orders = DeliveryOrder.objects.filter(id__in=delivery_order_ids)
            pick_wave.delivery_orders.set(delivery_orders)
        
        return pick_wave


class ApprovalSerializer(serializers.ModelSerializer):
    approver_name = serializers.CharField(source='approver.email', read_only=True)
    
    class Meta:
        model = Approval
        fields = '__all__'
        read_only_fields = ('approved_at', 'approver')


class DocumentCommentSerializer(serializers.ModelSerializer):
    author_name = serializers.CharField(source='author.email', read_only=True)
    
    class Meta:
        model = DocumentComment
        fields = '__all__'
        read_only_fields = ('created_at', 'author')


class DocumentAttachmentSerializer(serializers.ModelSerializer):
    uploaded_by_name = serializers.CharField(source='uploaded_by.email', read_only=True)
    
    class Meta:
        model = DocumentAttachment
        fields = '__all__'
        read_only_fields = ('uploaded_at', 'uploaded_by')


class SavedViewSerializer(serializers.ModelSerializer):
    class Meta:
        model = SavedView
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at')