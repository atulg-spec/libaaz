from django.contrib import admin
from django.urls import path, include
from django.contrib.auth import views as auth_views
from django.shortcuts import redirect

admin.site.site_header = "Urban Basics"
admin.site.site_title = "Pahnawa Admin Portal"
admin.site.index_title = "Welcome to Pahnawa Admin Portal"

urlpatterns = [
    path('admin/', admin.site.urls),
    path('login/', auth_views.LoginView.as_view(), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('', include('inventory.urls')),
    path('billing/', include('billing.urls')),
]
