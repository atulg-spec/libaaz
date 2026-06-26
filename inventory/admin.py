from django.contrib import admin
from .models import Product, StockMovement, Purchase


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'cost_price', 'min_selling_price', 'quantity')
    list_display_links = ('id', 'name')
    search_fields = ('name',)
    readonly_fields = ('min_selling_price', 'quantity')
    list_filter = []
    ordering = ('name',)

    fieldsets = (
        (None, {
            'fields': ('name', 'cost_price', 'min_selling_price', 'quantity')
        }),
    )


@admin.register(StockMovement)
class StockMovementAdmin(admin.ModelAdmin):
    list_display = ('id', 'product', 'movement_type', 'quantity', 'created_at', 'note')
    list_filter = ('movement_type', 'created_at')
    search_fields = ('product__name', 'note')
    readonly_fields = ('product', 'movement_type', 'quantity', 'created_at', 'note')
    ordering = ('-created_at',)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Purchase)
class PurchaseAdmin(admin.ModelAdmin):
    list_display = ('id', 'product', 'supplier_name', 'quantity', 'cost_price', 'total_amount', 'purchase_date', 'created_at')
    list_filter = ('purchase_date', 'created_at')
    search_fields = ('product__name', 'supplier_name', 'note')
    readonly_fields = ('total_amount', 'created_at')
    ordering = ('-purchase_date', '-created_at')

