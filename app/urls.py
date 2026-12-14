from django.contrib import admin
from django.urls import path, include
from apps import views

urlpatterns = [

    path('admin/', admin.site.urls),

    path('', views.home, name='home'),

    path('dashboard/', views.dashboard, name='dashboard'),

    path('stocks/', views.stock_data_page, name='stocks'),

    path('stock-analysis/', views.stock_analysis_page, name='stock-analysis'),

    path('prediction/', views.prediction_page, name='prediction'),

    path('register/', views.register, name='register'),

    path('login/', views.login_view, name='login'),

    path('logout/', views.logout_view, name='logout'),

    # ABOUT PAGE
    path('about/', views.about, name='about'),

    path('api/', include('apps.urls')),

]