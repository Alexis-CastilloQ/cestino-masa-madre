from django.contrib import admin

from .models import Categoria, DetallePedido, Pedido, Producto


@admin.register(Categoria)
class CategoriaAdmin(admin.ModelAdmin):
    list_display = ["nombre"]
    search_fields = ["nombre"]


@admin.register(Producto)
class ProductoAdmin(admin.ModelAdmin):
    list_display = ["nombre", "categoria", "precio", "stock", "estado_stock", "activo"]
    list_filter = ["categoria", "activo"]
    search_fields = ["nombre", "descripcion"]

    @admin.display(description="Estado de stock")
    def estado_stock(self, obj):
        if obj.sin_stock:
            return "Sin stock"
        if obj.stock_bajo:
            return f"Stock bajo (≤{Producto.STOCK_BAJO_UMBRAL})"
        return "OK"


class DetallePedidoInline(admin.TabularInline):
    model = DetallePedido
    extra = 0
    readonly_fields = ["producto", "nombre_producto", "cantidad", "precio_unitario"]
    can_delete = False


@admin.register(Pedido)
class PedidoAdmin(admin.ModelAdmin):
    list_display = ["id", "nombre_cliente", "usuario", "tipo_entrega", "total", "estado", "fecha"]
    list_filter = ["estado", "tipo_entrega", "fecha"]
    search_fields = ["nombre_cliente", "email_cliente"]
    inlines = [DetallePedidoInline]
    readonly_fields = ["total", "fecha"]
