
from django.contrib import admin
from django.urls import path, include

from apps import views


urlpatterns = [

    # Admin
    path('admin/', admin.site.urls),

    # Home
    path('', views.home, name='home'),

    # Register
    path('register/', views.register, name='register'),

    # Login
    path('login/', views.login_view, name='login'),

    # Logout
    path('logout/', views.logout_view, name='logout'),

    # Dashboard
    path('dashboard/', views.dashboard, name='dashboard'),

    # Stock Data
    path('stocks/', views.stock_data_page, name='stock-data'),

    # Stock Analysis
    path('stock-analysis/', views.stock_analysis_page, name='stock-analysis'),

    # Prediction
    path('prediction/', views.prediction_page, name='prediction'),

    # API URLs
    path('api/', include('apps.urls')),

]
