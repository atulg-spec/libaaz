from django.db import models, transaction
from django.core.exceptions import ValidationError
from django.utils import timezone
from decimal import Decimal, ROUND_HALF_UP

LOW_STOCK_THRESHOLD = 5


class Product(models.Model):
    name = models.CharField(max_length=255)
    cost_price = models.DecimalField(max_digits=10, decimal_places=2)
    min_selling_price = models.DecimalField(max_digits=10, decimal_places=2, editable=False)
    quantity = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name

    def calculate_min_selling_price(self):
        """Calculate min selling price as cost_price * 1.20, rounded to 2 decimal places."""
        return (Decimal(str(self.cost_price)) * Decimal('1.20')).quantize(
            Decimal('0.01'), rounding=ROUND_HALF_UP
        )

    def clean(self):
        """Validate that cost_price is positive and min_selling_price isn't tampered with."""
        if self.cost_price is not None and self.cost_price <= 0:
            raise ValidationError({'cost_price': 'Cost price must be greater than 0.'})
        # Recalculate the floor and reject any manually-set value below it
        if self.cost_price is not None:
            floor = self.calculate_min_selling_price()
            if self.min_selling_price and self.min_selling_price < floor:
                raise ValidationError({
                    'min_selling_price': f'Min selling price cannot be below ₹{floor} (cost × 1.20).'
                })

    def save(self, *args, **kwargs):
        """Auto-calculate min_selling_price before every save."""
        if self.cost_price:
            self.min_selling_price = self.calculate_min_selling_price()
        self.full_clean()
        super().save(*args, **kwargs)

    @property
    def is_low_stock(self):
        return self.quantity <= LOW_STOCK_THRESHOLD


class StockMovement(models.Model):
    MOVEMENT_CHOICES = [
        ('PURCHASE', 'Purchase'),
        ('SALES_RETURN', 'Sales Return'),
        ('SALES', 'Sale'),
        ('PURCHASE_RETURN', 'Purchase Return'),
    ]

    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='stock_movements')
    movement_type = models.CharField(max_length=20, choices=MOVEMENT_CHOICES)
    quantity = models.PositiveIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)
    note = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.get_movement_type_display()} - {self.quantity} - {self.product.name}"

    def clean(self):
        super().clean()
        if self.pk is None:
            # Validate positive quantity
            if self.quantity <= 0:
                raise ValidationError({'quantity': 'Quantity must be greater than 0.'})
            # Validate stock level for decreases
            if self.movement_type in ['SALES', 'PURCHASE_RETURN']:
                if self.product.quantity < self.quantity:
                    raise ValidationError(
                        f"Cannot complete {self.get_movement_type_display()} of {self.quantity} units. Only {self.product.quantity} units are in stock."
                    )

    def save(self, *args, **kwargs):
        is_new = self.pk is None
        self.full_clean()
        with transaction.atomic():
            if is_new:
                # Lock product row to avoid race conditions
                product = Product.objects.select_for_update().get(pk=self.product_id)
                if self.movement_type in ['PURCHASE', 'SALES_RETURN']:
                    product.quantity += self.quantity
                elif self.movement_type in ['SALES', 'PURCHASE_RETURN']:
                    if product.quantity < self.quantity:
                        raise ValidationError(
                            f"Insufficient stock for {product.name} (Available: {product.quantity}, requested: {self.quantity})."
                        )
                    product.quantity -= self.quantity
                product.save()
                self.product = product
            super().save(*args, **kwargs)


class Purchase(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='purchases')
    supplier_name = models.CharField(max_length=255, blank=True)
    quantity = models.PositiveIntegerField()
    cost_price = models.DecimalField(max_digits=10, decimal_places=2)
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, editable=False)
    purchase_date = models.DateField(default=timezone.localdate)
    note = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-purchase_date', '-created_at']

    def __str__(self):
        return f"Purchase #{self.id} - {self.product.name}"

    def save(self, *args, **kwargs):
        is_new = self.pk is None
        self.total_amount = Decimal(str(self.quantity)) * Decimal(str(self.cost_price))
        
        with transaction.atomic():
            super().save(*args, **kwargs)
            if is_new:
                # Create linked StockMovement
                note_str = self.note if self.note else f"Purchase from {self.supplier_name}" if self.supplier_name else "Purchase"
                StockMovement.objects.create(
                    product=self.product,
                    movement_type='PURCHASE',
                    quantity=self.quantity,
                    note=note_str
                )

