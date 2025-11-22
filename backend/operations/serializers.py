from rest_framework import serializers
from .models import (
    Receipt, ReceiptItem,
    DeliveryOrder, DeliveryItem,
    InternalTransfer, TransferItem,
    StockAdjustment, AdjustmentItem,
    StockLedger
)
from products.serializers import ProductSerializer, WarehouseSerializer


class ReceiptItemSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source='product.name', read_only=True)
    product_sku = serializers.CharField(source='product.sku', read_only=True)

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
        items_data = validated_data.pop('items')
        receipt = Receipt.objects.create(**validated_data)
        for item_data in items_data:
            ReceiptItem.objects.create(receipt=receipt, **item_data)
        return receipt


class DeliveryItemSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source='product.name', read_only=True)
    product_sku = serializers.CharField(source='product.sku', read_only=True)

    class Meta:
        model = DeliveryItem
        fields = '__all__'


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
    created_by_name = serializers.CharField(source='created_by.email', read_only=True)

    class Meta:
        model = StockLedger
        fields = '__all__'

