from django.db import models
from django.core.validators import MinValueValidator
from django.utils import timezone
from decimal import Decimal
from products.models import Product, Warehouse, StockItem
from accounts.models import User


class BaseDocument(models.Model):
    """Base class for all inventory documents"""
    DOCUMENT_STATUS = [
        ('draft', 'Draft'),
        ('waiting', 'Waiting'),
        ('ready', 'Ready'),
        ('done', 'Done'),
        ('canceled', 'Canceled'),
    ]

    document_number = models.CharField(max_length=100, unique=True, db_index=True)
    status = models.CharField(max_length=20, choices=DOCUMENT_STATUS, default='draft')
    warehouse = models.ForeignKey(Warehouse, on_delete=models.PROTECT, related_name='%(class)s_documents')
    created_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name='%(class)s_created')
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        abstract = True
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.__class__.__name__} - {self.document_number}"


class Receipt(BaseDocument):
    """Receipt - Incoming stock from vendors"""
    supplier = models.CharField(max_length=200)
    supplier_reference = models.CharField(max_length=100, blank=True)

    def save(self, *args, **kwargs):
        if not self.document_number:
            last_receipt = Receipt.objects.order_by('-id').first()
            num = (last_receipt.id if last_receipt else 0) + 1
            self.document_number = f"REC-{num:06d}"
        super().save(*args, **kwargs)

    def validate_and_complete(self):
        """Validate receipt and update stock"""
        if self.status != 'ready':
            return False, "Receipt must be in 'ready' status"
        
        # Update stock for each item
        for item in self.items.all():
            stock_item, created = StockItem.objects.get_or_create(
                product=item.product,
                warehouse=self.warehouse,
                defaults={'quantity': Decimal('0.00')}
            )
            stock_item.quantity += item.quantity_received
            stock_item.save()
        
        self.status = 'done'
        self.completed_at = timezone.now()
        self.save()
        return True, "Receipt completed successfully"


class ReceiptItem(models.Model):
    """Receipt Item"""
    receipt = models.ForeignKey(Receipt, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    quantity_ordered = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))]
    )
    quantity_received = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))]
    )
    unit_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)

    def __str__(self):
        return f"{self.receipt.document_number} - {self.product.name}"


class DeliveryOrder(BaseDocument):
    """Delivery Order - Outgoing stock to customers"""
    customer = models.CharField(max_length=200)
    customer_reference = models.CharField(max_length=100, blank=True)
    shipping_address = models.TextField(blank=True)

    def save(self, *args, **kwargs):
        if not self.document_number:
            last_delivery = DeliveryOrder.objects.order_by('-id').first()
            num = (last_delivery.id if last_delivery else 0) + 1
            self.document_number = f"DEL-{num:06d}"
        super().save(*args, **kwargs)

    def validate_and_complete(self):
        """Validate delivery and update stock"""
        if self.status != 'ready':
            return False, "Delivery must be in 'ready' status"
        
        # Check stock availability and update
        for item in self.items.all():
            try:
                stock_item = StockItem.objects.get(
                    product=item.product,
                    warehouse=self.warehouse
                )
            except StockItem.DoesNotExist:
                return False, f"No stock available for {item.product.name} in {self.warehouse.name}"
            
            if stock_item.available_quantity() < item.quantity:
                return False, f"Insufficient stock for {item.product.name}. Available: {stock_item.available_quantity()}, Required: {item.quantity}"
            
            stock_item.quantity -= item.quantity
            stock_item.save()
        
        self.status = 'done'
        self.completed_at = timezone.now()
        self.save()
        return True, "Delivery completed successfully"


class DeliveryItem(models.Model):
    """Delivery Item"""
    delivery = models.ForeignKey(DeliveryOrder, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    quantity = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))]
    )

    def __str__(self):
        return f"{self.delivery.document_number} - {self.product.name}"


class InternalTransfer(BaseDocument):
    """Internal Transfer - Move stock between warehouses"""
    to_warehouse = models.ForeignKey(Warehouse, on_delete=models.PROTECT, related_name='transfers_to')

    def save(self, *args, **kwargs):
        if not self.document_number:
            last_transfer = InternalTransfer.objects.order_by('-id').first()
            num = (last_transfer.id if last_transfer else 0) + 1
            self.document_number = f"TRF-{num:06d}"
        super().save(*args, **kwargs)

    def validate_and_complete(self):
        """Validate transfer and move stock"""
        if self.status != 'ready':
            return False, "Transfer must be in 'ready' status"
        
        if self.warehouse == self.to_warehouse:
            return False, "Source and destination warehouses cannot be the same"
        
        # Move stock
        for item in self.items.all():
            # Decrease from source warehouse
            try:
                from_stock = StockItem.objects.get(
                    product=item.product,
                    warehouse=self.warehouse
                )
            except StockItem.DoesNotExist:
                return False, f"No stock available for {item.product.name} in source warehouse {self.warehouse.name}"
            
            if from_stock.available_quantity() < item.quantity:
                return False, f"Insufficient stock for {item.product.name} in source warehouse. Available: {from_stock.available_quantity()}, Required: {item.quantity}"
            
            from_stock.quantity -= item.quantity
            from_stock.save()
            
            # Increase in destination warehouse
            to_stock, created = StockItem.objects.get_or_create(
                product=item.product,
                warehouse=self.to_warehouse,
                defaults={'quantity': Decimal('0.00')}
            )
            to_stock.quantity += item.quantity
            to_stock.save()
        
        self.status = 'done'
        self.completed_at = timezone.now()
        self.save()
        return True, "Transfer completed successfully"


class TransferItem(models.Model):
    """Transfer Item"""
    transfer = models.ForeignKey(InternalTransfer, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    quantity = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))]
    )

    def __str__(self):
        return f"{self.transfer.document_number} - {self.product.name}"


class StockAdjustment(BaseDocument):
    """Stock Adjustment - Fix inventory discrepancies"""
    reason = models.CharField(max_length=200)
    adjustment_type = models.CharField(
        max_length=20,
        choices=[
            ('increase', 'Increase'),
            ('decrease', 'Decrease'),
            ('set', 'Set to Value'),
        ],
        default='set'
    )

    def save(self, *args, **kwargs):
        if not self.document_number:
            last_adjustment = StockAdjustment.objects.order_by('-id').first()
            num = (last_adjustment.id if last_adjustment else 0) + 1
            self.document_number = f"ADJ-{num:06d}"
        super().save(*args, **kwargs)

    def validate_and_complete(self):
        """Validate adjustment and update stock"""
        if self.status != 'ready':
            return False, "Adjustment must be in 'ready' status"
        
        # Apply adjustments
        for item in self.items.all():
            stock_item, created = StockItem.objects.get_or_create(
                product=item.product,
                warehouse=self.warehouse,
                defaults={'quantity': Decimal('0.00')}
            )
            
            if self.adjustment_type == 'increase':
                stock_item.quantity += item.adjustment_quantity
            elif self.adjustment_type == 'decrease':
                stock_item.quantity = max(Decimal('0.00'), stock_item.quantity - item.adjustment_quantity)
            else:  # set
                stock_item.quantity = item.adjustment_quantity
            
            stock_item.save()
        
        self.status = 'done'
        self.completed_at = timezone.now()
        self.save()
        return True, "Adjustment completed successfully"


class AdjustmentItem(models.Model):
    """Adjustment Item"""
    adjustment = models.ForeignKey(StockAdjustment, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    current_quantity = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    adjustment_quantity = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))]
    )
    reason = models.TextField(blank=True)

    def __str__(self):
        return f"{self.adjustment.document_number} - {self.product.name}"


class StockLedger(models.Model):
    """Stock Ledger - Audit trail for all stock movements"""
    TRANSACTION_TYPES = [
        ('receipt', 'Receipt'),
        ('delivery', 'Delivery'),
        ('transfer_out', 'Transfer Out'),
        ('transfer_in', 'Transfer In'),
        ('adjustment', 'Adjustment'),
    ]

    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    warehouse = models.ForeignKey(Warehouse, on_delete=models.PROTECT)
    transaction_type = models.CharField(max_length=20, choices=TRANSACTION_TYPES)
    document_number = models.CharField(max_length=100)
    quantity = models.DecimalField(max_digits=10, decimal_places=2)
    balance_after = models.DecimalField(max_digits=10, decimal_places=2)
    reference = models.CharField(max_length=200, blank=True)
    created_by = models.ForeignKey(User, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['product', 'warehouse', '-created_at']),
            models.Index(fields=['document_number']),
        ]

    def __str__(self):
        return f"{self.transaction_type} - {self.product.name} - {self.quantity}"

