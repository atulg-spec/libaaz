from django.urls import path
from . import views

app_name = 'billing'

urlpatterns = [
    path('', views.billing_counter, name='counter'),
    path('submit/', views.submit_bill, name='submit'),
    path('receipt/<int:pk>/', views.receipt_view, name='receipt'),
    path('history/', views.bill_history, name='history'),
]
