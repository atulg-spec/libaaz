from django.contrib import admin
from .models import Bill, BillItem


class BillItemInline(admin.TabularInline):
    model = BillItem
    extra = 0
    readonly_fields = ('line_total',)
    fields = ('product', 'product_name_snapshot', 'quantity', 'unit_price', 'line_total')


@admin.register(Bill)
class BillAdmin(admin.ModelAdmin):
    list_display = ('bill_number', 'customer_name', 'customer_phone', 'total_amount', 'created_at')
    list_display_links = ('bill_number',)
    search_fields = ('bill_number', 'customer_name', 'customer_phone')
    readonly_fields = ('bill_number', 'total_amount', 'created_at')
    inlines = [BillItemInline]
    ordering = ('-created_at',)


@admin.register(BillItem)
class BillItemAdmin(admin.ModelAdmin):
    list_display = ('bill', 'product_name_snapshot', 'quantity', 'unit_price', 'line_total')
    readonly_fields = ('line_total',)
