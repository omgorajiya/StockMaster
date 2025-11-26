from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.db.models import Q, Count, Sum, Avg, F, DecimalField
from django.utils import timezone
from datetime import timedelta
from decimal import Decimal
from products.models import Product, StockItem
from operations.models import Receipt, DeliveryOrder, InternalTransfer, StockAdjustment, ReceiptItem, DeliveryItem


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def dashboard_kpis(request):
    """Get dashboard KPIs"""
    from products.models import StockItem
    from django.db.models import Sum, Q
    
    # Total Products in Stock
    total_products = Product.objects.filter(is_active=True).count()
    
    # Optimize: Use aggregation instead of iterating
    # Get all stock items grouped by product
    stock_by_product = StockItem.objects.values('product').annotate(
        total_quantity=Sum('quantity')
    )
    
    # Create a dict for quick lookup
    stock_dict = {item['product']: item['total_quantity'] for item in stock_by_product}
    
    # Low Stock / Out of Stock Items
    low_stock_count = 0
    out_of_stock_count = 0
    products = Product.objects.filter(is_active=True).select_related('category')
    
    for product in products:
        total_stock = stock_dict.get(product.id, 0)
        if total_stock == 0:
            out_of_stock_count += 1
        elif total_stock <= product.reorder_level:
            low_stock_count += 1
    
    # Pending Receipts
    pending_receipts = Receipt.objects.filter(
        status__in=['draft', 'waiting', 'ready']
    ).count()
    
    # Pending Deliveries
    pending_deliveries = DeliveryOrder.objects.filter(
        status__in=['draft', 'waiting', 'ready']
    ).count()
    
    # Internal Transfers Scheduled
    scheduled_transfers = InternalTransfer.objects.filter(
        status__in=['draft', 'waiting', 'ready']
    ).count()
    
    return Response({
        'total_products': total_products,
        'low_stock_items': low_stock_count,
        'out_of_stock_items': out_of_stock_count,
        'pending_receipts': pending_receipts,
        'pending_deliveries': pending_deliveries,
        'scheduled_transfers': scheduled_transfers,
    })


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def recent_activities(request):
    """Get recent activities"""
    limit = int(request.query_params.get('limit', 10))
    
    # Optimize: Use select_related to avoid N+1 queries
    # Get recent receipts
    recent_receipts = Receipt.objects.select_related('warehouse').order_by('-created_at')[:limit]
    receipts_data = [{
        'type': 'receipt',
        'document_number': r.document_number,
        'status': r.status,
        'warehouse': r.warehouse.name,
        'created_at': r.created_at,
    } for r in recent_receipts]
    
    # Get recent deliveries
    recent_deliveries = DeliveryOrder.objects.select_related('warehouse').order_by('-created_at')[:limit]
    deliveries_data = [{
        'type': 'delivery',
        'document_number': d.document_number,
        'status': d.status,
        'warehouse': d.warehouse.name,
        'created_at': d.created_at,
    } for d in recent_deliveries]
    
    # Get recent transfers
    recent_transfers = InternalTransfer.objects.select_related('warehouse', 'to_warehouse').order_by('-created_at')[:limit]
    transfers_data = [{
        'type': 'transfer',
        'document_number': t.document_number,
        'status': t.status,
        'from_warehouse': t.warehouse.name,
        'to_warehouse': t.to_warehouse.name,
        'created_at': t.created_at,
    } for t in recent_transfers]
    
    # Combine and sort by date
    all_activities = receipts_data + deliveries_data + transfers_data
    all_activities.sort(key=lambda x: x['created_at'], reverse=True)
    
    return Response(all_activities[:limit])


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def low_stock_products(request):
    """Get products with low stock"""
    from products.models import StockItem
    from django.db.models import Sum
    
    # Optimize: Use aggregation
    stock_by_product = StockItem.objects.values('product').annotate(
        total_quantity=Sum('quantity')
    )
    stock_dict = {item['product']: item['total_quantity'] for item in stock_by_product}
    
    products = Product.objects.filter(is_active=True).select_related('category')
    low_stock_products = []
    
    for product in products:
        total_stock = stock_dict.get(product.id, 0)
        if total_stock <= product.reorder_level:
            low_stock_products.append({
                'id': product.id,
                'name': product.name,
                'sku': product.sku,
                'category': product.category.name if product.category else None,
                'current_stock': float(total_stock),
                'reorder_level': float(product.reorder_level),
                'reorder_quantity': float(product.reorder_quantity),
            })
    
    return Response(low_stock_products)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def abc_analysis(request):
    """ABC Analysis - Pareto Principle (80/20 rule)"""
    from products.models import StockItem
    from django.db.models import Sum
    
    # Get all products with their stock values
    products = Product.objects.filter(is_active=True).select_related('category')
    stock_by_product = StockItem.objects.values('product').annotate(
        total_quantity=Sum('quantity')
    )
    stock_dict = {item['product']: item['total_quantity'] for item in stock_by_product}
    
    # Calculate product values (assuming unit price from receipts)
    product_data = []
    for product in products:
        total_stock = stock_dict.get(product.id, 0)
        # Get average unit price from receipts
        avg_price = ReceiptItem.objects.filter(
            product=product
        ).aggregate(avg=Avg('unit_price'))['avg'] or Decimal('0.00')
        
        total_value = Decimal(total_stock) * Decimal(avg_price)
        product_data.append({
            'product_id': product.id,
            'product_name': product.name,
            'sku': product.sku,
            'category': product.category.name if product.category else None,
            'stock_quantity': float(total_stock),
            'unit_price': float(avg_price),
            'total_value': float(total_value),
        })
    
    # Sort by total value descending
    product_data.sort(key=lambda x: x['total_value'], reverse=True)
    
    # Calculate cumulative percentage
    total_value = sum(p['total_value'] for p in product_data)
    cumulative_value = 0
    
    for product in product_data:
        cumulative_value += product['total_value']
        cumulative_percentage = (cumulative_value / total_value * 100) if total_value > 0 else 0
        
        # Classify: A = top 20%, B = next 30%, C = bottom 50%
        if cumulative_percentage <= 80:
            product['classification'] = 'A'
        elif cumulative_percentage <= 95:
            product['classification'] = 'B'
        else:
            product['classification'] = 'C'
    
    return Response({
        'products': product_data,
        'summary': {
            'total_products': len(product_data),
            'total_value': float(total_value),
            'class_a_count': sum(1 for p in product_data if p['classification'] == 'A'),
            'class_b_count': sum(1 for p in product_data if p['classification'] == 'B'),
            'class_c_count': sum(1 for p in product_data if p['classification'] == 'C'),
        }
    })


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def inventory_turnover(request):
    """Calculate Inventory Turnover Ratio.

    Optimized to avoid per-stock-item price aggregations by precomputing
    average prices and stock quantities in a small number of queries.
    """
    from products.models import StockItem
    from django.db.models import Sum, Avg
    from datetime import timedelta

    # Get date range (default: last 12 months)
    months = int(request.query_params.get('months', 12))
    end_date = timezone.now()
    start_date = end_date - timedelta(days=months * 30)

    # Calculate COGS (Cost of Goods Sold) from deliveries
    cogs = DeliveryItem.objects.filter(
        delivery__status='done',
        delivery__completed_at__gte=start_date,
        delivery__completed_at__lte=end_date
    ).aggregate(
        total_quantity=Sum('quantity')
    )['total_quantity'] or 0

    # Precompute average unit price per product from receipts in a single query
    price_by_product = ReceiptItem.objects.values('product').annotate(
        avg_price=Avg('unit_price')
    )
    price_dict = {
        item['product']: Decimal(item['avg_price'] or 0)
        for item in price_by_product
    }

    # Precompute total stock quantity per product
    stock_by_product = StockItem.objects.values('product').annotate(
        total_quantity=Sum('quantity')
    )

    total_inventory_value = Decimal('0.00')
    for item in stock_by_product:
        product_id = item['product']
        quantity = Decimal(item['total_quantity'] or 0)
        avg_price = price_dict.get(product_id, Decimal('0.00'))
        total_inventory_value += quantity * avg_price

    # Average inventory (simplified - using current inventory)
    avg_inventory = total_inventory_value

    # Inventory Turnover Ratio = COGS / Average Inventory
    turnover_ratio = float(cogs / avg_inventory) if avg_inventory > 0 else 0

    return Response({
        'turnover_ratio': turnover_ratio,
        'cogs': float(cogs),
        'average_inventory': float(avg_inventory),
        'period_months': months,
        'start_date': start_date,
        'end_date': end_date,
    })


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def analytics_dashboard(request):
    """Comprehensive analytics dashboard"""
    from products.models import StockItem
    from django.db.models import Sum, Avg, Count
    
    # ABC Analysis summary
    products = Product.objects.filter(is_active=True)
    stock_by_product = StockItem.objects.values('product').annotate(
        total_quantity=Sum('quantity')
    )
    stock_dict = {item['product']: item['total_quantity'] for item in stock_by_product}
    
    # Calculate product values
    product_values = []
    for product in products:
        total_stock = stock_dict.get(product.id, 0)
        avg_price = ReceiptItem.objects.filter(
            product=product
        ).aggregate(avg=Avg('unit_price'))['avg'] or Decimal('0.00')
        total_value = Decimal(total_stock) * Decimal(avg_price)
        product_values.append(total_value)
    
    product_values.sort(reverse=True)
    total_value = sum(product_values)
    
    # Classify products
    class_a_value = sum(product_values[:int(len(product_values) * 0.2)]) if product_values else 0
    class_b_value = sum(product_values[int(len(product_values) * 0.2):int(len(product_values) * 0.5)]) if product_values else 0
    class_c_value = sum(product_values[int(len(product_values) * 0.5):]) if product_values else 0
    
    # Inventory turnover
    months = 12
    end_date = timezone.now()
    start_date = end_date - timedelta(days=months * 30)
    
    cogs = DeliveryItem.objects.filter(
        delivery__status='done',
        delivery__completed_at__gte=start_date,
        delivery__completed_at__lte=end_date
    ).aggregate(total=Sum('quantity'))['total'] or 0
    
    avg_inventory = sum(stock_dict.values()) if stock_dict else 1
    turnover_ratio = float(cogs / avg_inventory) if avg_inventory > 0 else 0
    
    # Dead stock (items not moved in 6+ months)
    six_months_ago = timezone.now() - timedelta(days=180)
    active_products = set(
        DeliveryItem.objects.filter(
            delivery__completed_at__gte=six_months_ago
        ).values_list('product_id', flat=True).distinct()
    )
    
    dead_stock_products = [p for p in products if p.id not in active_products]
    dead_stock_value = sum([
        float(stock_dict.get(p.id, 0)) * float(
            ReceiptItem.objects.filter(product=p).aggregate(avg=Avg('unit_price'))['avg'] or 0
        ) for p in dead_stock_products
    ])
    
    return Response({
        'abc_analysis': {
            'class_a': {
                'count': int(len(product_values) * 0.2),
                'value': float(class_a_value),
                'percentage': float((class_a_value / total_value * 100)) if total_value > 0 else 0,
            },
            'class_b': {
                'count': int(len(product_values) * 0.3),
                'value': float(class_b_value),
                'percentage': float((class_b_value / total_value * 100)) if total_value > 0 else 0,
            },
            'class_c': {
                'count': int(len(product_values) * 0.5),
                'value': float(class_c_value),
                'percentage': float((class_c_value / total_value * 100)) if total_value > 0 else 0,
            },
        },
        'inventory_turnover': {
            'ratio': turnover_ratio,
            'cogs': float(cogs),
            'average_inventory': float(avg_inventory),
        },
        'dead_stock': {
            'product_count': len(dead_stock_products),
            'total_value': dead_stock_value,
        },
        'total_inventory_value': float(total_value),
    })

