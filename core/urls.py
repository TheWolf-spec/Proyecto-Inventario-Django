from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('movimiento/nuevo/', views.nuevo_movimiento, name='nuevo_movimiento'),
    path('producto/nuevo/', views.nuevo_producto, name='nuevo_producto'),
]