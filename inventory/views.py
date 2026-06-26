from decimal import Decimal, InvalidOperation
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from django.db.models import Sum, Count, Q
from django.db import transaction
from django.core.exceptions import ValidationError
from .models import Product, LOW_STOCK_THRESHOLD, StockMovement, Purchase
from billing.models import Bill


@login_required
def home(request):
    today = timezone.localdate()
    today_bills = Bill.objects.filter(created_at__date=today)
    today_sales = today_bills.aggregate(total=Sum('total_amount'))['total'] or 0
    today_count = today_bills.count()
    low_stock_products = Product.objects.filter(quantity__lte=LOW_STOCK_THRESHOLD).order_by('quantity')
    recent_bills = Bill.objects.order_by('-created_at')[:5]
    context = {
        'today_sales': today_sales,
        'today_count': today_count,
        'low_stock_products': low_stock_products,
        'low_stock_threshold': LOW_STOCK_THRESHOLD,
        'recent_bills': recent_bills,
    }
    return render(request, 'home.html', context)


@login_required
def product_list(request):
    q = request.GET.get('q', '').strip()
    sort = request.GET.get('sort', 'name')

    products = Product.objects.all()
    if q:
        products = products.filter(name__icontains=q)

    sort_map = {
        'name': 'name',
        'qty_asc': 'quantity',
        'recent': '-id',
    }
    products = products.order_by(sort_map.get(sort, 'name'))

    context = {
        'products': products,
        'q': q,
        'sort': sort,
        'low_stock_threshold': LOW_STOCK_THRESHOLD,
    }
    return render(request, 'inventory/list.html', context)


@login_required
def product_add(request):
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        cost_price = request.POST.get('cost_price', '').strip()
        quantity = request.POST.get('quantity', '0').strip()

        errors = {}
        if not name:
            errors['name'] = 'Product name is required.'
        try:
            cost_price_val = float(cost_price)
            if cost_price_val <= 0:
                errors['cost_price'] = 'Cost price must be greater than 0.'
        except (ValueError, TypeError):
            errors['cost_price'] = 'Enter a valid cost price.'
        try:
            qty_val = int(quantity)
            if qty_val < 0:
                errors['quantity'] = 'Quantity cannot be negative.'
        except (ValueError, TypeError):
            errors['quantity'] = 'Enter a valid quantity.'

        if not errors:
            try:
                with transaction.atomic():
                    product = Product(name=name, cost_price=cost_price_val, quantity=0)
                    product.save()
                    if qty_val > 0:
                        StockMovement.objects.create(
                            product=product,
                            movement_type='PURCHASE',
                            quantity=qty_val,
                            note='Starting Inventory'
                        )
                messages.success(request, f'Product "{name}" added successfully.')
                return redirect('inventory:product_list')
            except Exception as e:
                errors['non_field'] = str(e)

        return render(request, 'inventory/form.html', {
            'errors': errors,
            'form_data': request.POST,
            'action': 'Add',
        })

    return render(request, 'inventory/form.html', {'action': 'Add', 'form_data': {}})


@login_required
def product_edit(request, pk):
    product = get_object_or_404(Product, pk=pk)
    stock_movements = product.stock_movements.all().order_by('-created_at')

    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        cost_price = request.POST.get('cost_price', '').strip()

        errors = {}
        if not name:
            errors['name'] = 'Product name is required.'
        try:
            cost_price_val = float(cost_price)
            if cost_price_val <= 0:
                errors['cost_price'] = 'Cost price must be greater than 0.'
        except (ValueError, TypeError):
            errors['cost_price'] = 'Enter a valid cost price.'

        if not errors:
            try:
                product.name = name
                product.cost_price = cost_price_val
                product.save()
                messages.success(request, f'Product "{name}" updated successfully.')
                return redirect('inventory:product_list')
            except Exception as e:
                errors['non_field'] = str(e)

        return render(request, 'inventory/form.html', {
            'product': product,
            'errors': errors,
            'form_data': request.POST,
            'stock_movements': stock_movements,
            'action': 'Edit',
        })

    return render(request, 'inventory/form.html', {
        'product': product,
        'form_data': {
            'name': product.name,
            'cost_price': product.cost_price,
            'quantity': product.quantity,
        },
        'stock_movements': stock_movements,
        'action': 'Edit',
    })


@login_required
def product_adjust_stock(request, pk):
    if request.method == 'POST':
        product = get_object_or_404(Product, pk=pk)
        movement_type = request.POST.get('movement_type', '').strip()
        qty_str = request.POST.get('quantity', '').strip()
        note = request.POST.get('note', '').strip()

        if movement_type not in ['SALES_RETURN', 'PURCHASE_RETURN']:
            messages.error(request, 'Invalid adjustment type.')
            return redirect('inventory:product_list')

        try:
            quantity = int(qty_str)
            if quantity <= 0:
                messages.error(request, 'Quantity must be greater than 0.')
                return redirect('inventory:product_list')
        except (ValueError, TypeError):
            messages.error(request, 'Invalid quantity entered.')
            return redirect('inventory:product_list')

        try:
            with transaction.atomic():
                StockMovement.objects.create(
                    product=product,
                    movement_type=movement_type,
                    quantity=quantity,
                    note=note
                )
            action_desc = "Returned sales" if movement_type == 'SALES_RETURN' else "Returned purchase"
            messages.success(request, f'{action_desc} of {quantity} units logged for "{product.name}".')
        except ValidationError as e:
            messages.error(request, f'Adjustment failed: {", ".join(e.messages) if hasattr(e, "messages") else str(e)}')
        except Exception as e:
            messages.error(request, f'Adjustment failed: {str(e)}')

    return redirect('inventory:product_list')


@login_required
def purchase_list(request):
    product_id = request.GET.get('product_id', '').strip()
    date_filter = request.GET.get('date', '').strip()

    purchases = Purchase.objects.select_related('product').all()

    if product_id:
        purchases = purchases.filter(product_id=product_id)
    if date_filter:
        try:
            purchases = purchases.filter(purchase_date=date_filter)
        except ValueError:
            pass

    purchases = purchases.order_by('-purchase_date', '-created_at')

    # Aggregate stats for summary cards
    stats = purchases.aggregate(
        total_spend=Sum('total_amount'),
        total_qty=Sum('quantity'),
        total_count=Count('id')
    )

    context = {
        'purchases': purchases,
        'products': Product.objects.all(),
        'selected_product_id': int(product_id) if product_id.isdigit() else '',
        'selected_date': date_filter,
        'total_spend': stats['total_spend'] or 0,
        'total_qty': stats['total_qty'] or 0,
        'total_count': stats['total_count'] or 0,
    }
    return render(request, 'inventory/purchase_list.html', context)


@login_required
def purchase_new(request):
    products = Product.objects.all()

    if request.method == 'POST':
        product_id = request.POST.get('product', '').strip()
        supplier_name = request.POST.get('supplier_name', '').strip()
        qty_str = request.POST.get('quantity', '').strip()
        cost_str = request.POST.get('cost_price', '').strip()
        date_str = request.POST.get('purchase_date', '').strip()
        note = request.POST.get('note', '').strip()

        errors = {}
        try:
            product = Product.objects.get(pk=product_id)
        except (Product.DoesNotExist, ValueError, TypeError):
            errors['product'] = 'Select a valid product.'
            product = None

        try:
            quantity = int(qty_str)
            if quantity <= 0:
                errors['quantity'] = 'Quantity must be greater than 0.'
        except (ValueError, TypeError):
            errors['quantity'] = 'Enter a valid quantity.'

        try:
            cost_price = Decimal(cost_str)
            if cost_price <= 0:
                errors['cost_price'] = 'Cost price must be greater than 0.'
        except (ValueError, TypeError, InvalidOperation):
            errors['cost_price'] = 'Enter a valid cost price.'

        purchase_date = timezone.localdate()
        if date_str:
            try:
                from datetime import date
                purchase_date = date.fromisoformat(date_str)
            except ValueError:
                errors['purchase_date'] = 'Enter a valid date (YYYY-MM-DD).'

        if not errors and product:
            try:
                with transaction.atomic():
                    purchase = Purchase(
                        product=product,
                        supplier_name=supplier_name,
                        quantity=quantity,
                        cost_price=cost_price,
                        purchase_date=purchase_date,
                        note=note
                    )
                    purchase.save()
                messages.success(request, f'Purchase of {quantity} units of "{product.name}" recorded successfully.')
                return redirect('inventory:purchase_list')
            except Exception as e:
                errors['non_field'] = str(e)

        return render(request, 'inventory/purchase_new.html', {
            'products': products,
            'errors': errors,
            'form_data': request.POST,
            'preselected_product_id': int(product_id) if product_id.isdigit() else '',
        })

    # GET request
    preselected_product_id = request.GET.get('product_id', '').strip()
    return render(request, 'inventory/purchase_new.html', {
        'products': products,
        'preselected_product_id': int(preselected_product_id) if preselected_product_id.isdigit() else '',
        'form_data': {
            'purchase_date': timezone.localdate().isoformat(),
        }
    })

