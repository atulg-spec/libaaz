import json
from decimal import Decimal, InvalidOperation
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.views.decorators.csrf import csrf_exempt
from django.db import transaction
from django.utils import timezone
from inventory.models import Product, StockMovement
from .models import Bill, BillItem


@login_required
def billing_counter(request):
    products = Product.objects.filter(quantity__gt=0).order_by('name')
    products_json = json.dumps([
        {
            'id': p.id,
            'name': p.name,
            'min_selling_price': str(p.min_selling_price),
            'quantity': p.quantity,
        }
        for p in products
    ])
    return render(request, 'billing/counter.html', {'products_json': products_json})


@login_required
@require_POST
def submit_bill(request):
    try:
        data = json.loads(request.body)
    except (json.JSONDecodeError, Exception):
        return JsonResponse({'error': 'Invalid request data.'}, status=400)

    cart_items = data.get('items', [])
    customer_name = data.get('customer_name', '').strip()
    customer_phone = data.get('customer_phone', '').strip()

    if not cart_items:
        return JsonResponse({'error': 'Bill must have at least one item.'}, status=400)

    errors = []
    validated_items = []

    for item in cart_items:
        try:
            product_id = int(item['product_id'])
            qty = int(item['quantity'])
            unit_price = Decimal(str(item['unit_price']))
        except (KeyError, ValueError, InvalidOperation):
            errors.append('Invalid item data submitted.')
            continue

        try:
            product = Product.objects.select_for_update().get(pk=product_id)
        except Product.DoesNotExist:
            errors.append(f'Product ID {product_id} not found.')
            continue

        if unit_price < product.min_selling_price:
            errors.append(
                f'Price for "{product.name}" (₹{unit_price}) is below minimum selling price (₹{product.min_selling_price}).'
            )
        if qty <= 0:
            errors.append(f'Quantity for "{product.name}" must be at least 1.')
        if qty > product.quantity:
            errors.append(
                f'Not enough stock for "{product.name}". Available: {product.quantity}, requested: {qty}.'
            )

        validated_items.append({
            'product': product,
            'quantity': qty,
            'unit_price': unit_price,
        })

    if errors:
        return JsonResponse({'error': ' | '.join(errors)}, status=400)

    try:
        with transaction.atomic():
            total = sum(
                Decimal(str(i['quantity'])) * i['unit_price'] for i in validated_items
            )
            bill = Bill.objects.create(
                customer_name=customer_name,
                customer_phone=customer_phone,
                total_amount=total,
            )
            for item in validated_items:
                product = item['product']
                BillItem.objects.create(
                    bill=bill,
                    product=product,
                    product_name_snapshot=product.name,
                    quantity=item['quantity'],
                    unit_price=item['unit_price'],
                )
                # Deduct stock by creating a StockMovement
                StockMovement.objects.create(
                    product=product,
                    movement_type='SALES',
                    quantity=item['quantity'],
                    note=f"Bill {bill.bill_number}"
                )

        return JsonResponse({'success': True, 'bill_id': bill.pk, 'bill_number': bill.bill_number})

    except Exception as e:
        return JsonResponse({'error': f'Failed to create bill: {str(e)}'}, status=500)


@login_required
def receipt_view(request, pk):
    bill = get_object_or_404(Bill.objects.prefetch_related('items'), pk=pk)
    return render(request, 'billing/receipt.html', {'bill': bill})


@login_required
def bill_history(request):
    date_filter = request.GET.get('date', '')
    bills = Bill.objects.prefetch_related('items').order_by('-created_at')
    if date_filter:
        try:
            from datetime import date
            filter_date = date.fromisoformat(date_filter)
            bills = bills.filter(created_at__date=filter_date)
        except ValueError:
            pass
    context = {'bills': bills, 'date_filter': date_filter}
    return render(request, 'billing/history.html', context)
