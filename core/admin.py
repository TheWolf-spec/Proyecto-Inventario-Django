from django.contrib import admin
from .models import Categoria, Proveedor, Producto, MovimientoStock

@admin.register(Producto)
class ProductoAdmin(admin.ModelAdmin):
    list_display = ('codigo', 'nombre', 'categoria', 'stock_actual', 'stock_minimo', 'activo')
    list_filter = ('categoria', 'activo')
    search_fields = ('codigo', 'nombre')

@admin.register(MovimientoStock)
class MovimientoStockAdmin(admin.ModelAdmin):
    list_display = ('fecha', 'producto', 'tipo', 'cantidad', 'usuario_registro')
    list_filter = ('tipo', 'fecha')
    search_fields = ('producto__codigo', 'producto__nombre')
    ordering = ('-fecha',) # Del más reciente al más antiguo

@admin.register(Proveedor)
class ProveedorAdmin(admin.ModelAdmin):
    list_display = ('razon_social', 'nit', 'telefono', 'activo')
    list_filter = ('activo',)
    search_fields = ('nit', 'razon_social')

admin.site.register(Categoria)