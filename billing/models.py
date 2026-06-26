from django.db import models
from django.utils import timezone
from decimal import Decimal
from inventory.models import Product


class Bill(models.Model):
    bill_number = models.CharField(max_length=20, unique=True, editable=False)
    customer_name = models.CharField(max_length=255, blank=True)
    customer_phone = models.CharField(max_length=20, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.bill_number

    def save(self, *args, **kwargs):
        if not self.bill_number:
            self.bill_number = self._generate_bill_number()
        super().save(*args, **kwargs)

    @staticmethod
    def _generate_bill_number():
        """Generate a human-friendly bill number: LB-YYYYMMDD-NNNN."""
        today = timezone.localdate()
        date_str = today.strftime('%Y%m%d')
        # Count existing bills for today and add 1
        count = Bill.objects.filter(created_at__date=today).count() + 1
        return f'LB-{date_str}-{count:04d}'


class BillItem(models.Model):
    bill = models.ForeignKey(Bill, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(
        Product, on_delete=models.SET_NULL, null=True, blank=True, related_name='bill_items'
    )
    product_name_snapshot = models.CharField(max_length=255)
    quantity = models.PositiveIntegerField()
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    line_total = models.DecimalField(max_digits=12, decimal_places=2, editable=False)

    def __str__(self):
        return f'{self.product_name_snapshot} × {self.quantity}'

    def save(self, *args, **kwargs):
        self.line_total = Decimal(str(self.quantity)) * Decimal(str(self.unit_price))
        super().save(*args, **kwargs)
