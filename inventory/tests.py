from django.test import TestCase
from django.core.exceptions import ValidationError
from decimal import Decimal
from .models import Product, StockMovement, Purchase

class InventoryTestCase(TestCase):
    def setUp(self):
        self.product = Product.objects.create(name="Test Product", cost_price=Decimal("100.00"))

    def test_starting_inventory_product_save(self):
        # By default product has 0 quantity
        self.assertEqual(self.product.quantity, 0)
        
        # Test creating product with starting quantity using product_add logic
        product_new = Product.objects.create(name="New Product", cost_price=Decimal("50.00"), quantity=0)
        StockMovement.objects.create(
            product=product_new,
            movement_type='PURCHASE',
            quantity=10,
            note='Starting Inventory'
        )
        product_new.refresh_from_db()
        self.assertEqual(product_new.quantity, 10)
        self.assertEqual(product_new.stock_movements.count(), 1)

    def test_purchase_creates_stock_movement_and_adds_quantity(self):
        # Create a Purchase entry
        purchase = Purchase.objects.create(
            product=self.product,
            supplier_name="Supplier X",
            quantity=5,
            cost_price=Decimal("95.00"),
            note="Test Purchase"
        )
        
        # Verify total amount is calculated
        self.assertEqual(purchase.total_amount, Decimal("475.00"))
        
        # Verify product quantity is updated
        self.product.refresh_from_db()
        self.assertEqual(self.product.quantity, 5)
        
        # Verify a StockMovement is created
        movement = StockMovement.objects.get(product=self.product, movement_type='PURCHASE')
        self.assertEqual(movement.quantity, 5)
        self.assertEqual(movement.note, "Test Purchase")

    def test_stock_movement_sales_return(self):
        # Log a sales return (+)
        StockMovement.objects.create(
            product=self.product,
            movement_type='SALES_RETURN',
            quantity=3,
            note='Customer Return'
        )
        self.product.refresh_from_db()
        self.assertEqual(self.product.quantity, 3)

    def test_stock_movement_purchase_return_success(self):
        # Log purchase first to have stock
        Purchase.objects.create(
            product=self.product,
            supplier_name="Supplier X",
            quantity=10,
            cost_price=Decimal("95.00"),
        )
        self.product.refresh_from_db()
        self.assertEqual(self.product.quantity, 10)

        # Return some units (-)
        StockMovement.objects.create(
            product=self.product,
            movement_type='PURCHASE_RETURN',
            quantity=4,
            note='Damaged goods return'
        )
        self.product.refresh_from_db()
        self.assertEqual(self.product.quantity, 6)

    def test_stock_movement_purchase_return_insufficient_stock(self):
        # Attempt to return stock when current stock is 0
        with self.assertRaises(ValidationError):
            StockMovement.objects.create(
                product=self.product,
                movement_type='PURCHASE_RETURN',
                quantity=1
            )

