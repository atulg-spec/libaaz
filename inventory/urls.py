from django.urls import path
from . import views

app_name = 'inventory'

urlpatterns = [
    path('', views.home, name='home'),
    path('inventory/', views.product_list, name='product_list'),
    path('inventory/add/', views.product_add, name='product_add'),
    path('inventory/edit/<int:pk>/', views.product_edit, name='product_edit'),
    path('inventory/adjust-stock/<int:pk>/', views.product_adjust_stock, name='product_adjust_stock'),
    path('inventory/purchases/', views.purchase_list, name='purchase_list'),
    path('inventory/purchases/new/', views.purchase_new, name='purchase_new'),
]
