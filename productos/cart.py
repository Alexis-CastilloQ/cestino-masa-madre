"""
Carrito de compras basado en sesión (HU02).

Se guarda como un diccionario {str(producto_id): cantidad} dentro de
request.session, por lo que persiste mientras dure la sesión del
usuario (autenticado o invitado) y sobrevive a la navegación entre
páginas, tal como piden los criterios de aceptación de HU02.
"""

from decimal import Decimal

from .models import Producto

SESSION_KEY = "carrito"


class Carrito:
    def __init__(self, request):
        self.session = request.session
        carrito = self.session.get(SESSION_KEY)
        if carrito is None:
            carrito = {}
            self.session[SESSION_KEY] = carrito
        self.carrito = carrito

    def _guardar(self):
        self.session[SESSION_KEY] = self.carrito
        self.session.modified = True

    def agregar(self, producto: Producto, cantidad: int = 1):
        """Agrega `cantidad` unidades sin superar el stock disponible.

        Devuelve (ok, cantidad_final, mensaje) para que la vista pueda
        informar al usuario si se ajustó la cantidad por falta de stock.
        """
        clave = str(producto.id)
        actual = self.carrito.get(clave, 0)
        deseada = actual + cantidad
        mensaje = None

        if producto.stock <= 0:
            return False, actual, "Este producto no tiene stock disponible."

        if deseada > producto.stock:
            deseada = producto.stock
            mensaje = f"No hay suficiente stock, se ajustó a {deseada} unidad(es)."

        self.carrito[clave] = deseada
        self._guardar()
        return True, deseada, mensaje

    def actualizar_cantidad(self, producto: Producto, cantidad: int):
        clave = str(producto.id)
        if cantidad <= 0:
            self.eliminar(producto)
            return 0, "Producto eliminado del carrito."

        mensaje = None
        if cantidad > producto.stock:
            cantidad = producto.stock
            mensaje = f"No hay suficiente stock, se ajustó a {cantidad} unidad(es)."

        if cantidad == 0:
            self.eliminar(producto)
            return 0, "Sin stock disponible, producto eliminado del carrito."

        self.carrito[clave] = cantidad
        self._guardar()
        return cantidad, mensaje

    def eliminar(self, producto: Producto):
        clave = str(producto.id)
        if clave in self.carrito:
            del self.carrito[clave]
            self._guardar()

    def vaciar(self):
        self.session[SESSION_KEY] = {}
        self._guardar()

    def items(self):
        """Devuelve una lista de dicts listos para la plantilla, con
        subtotales calculados, y limpia del carrito cualquier producto
        que ya no exista o haya quedado inactivo."""
        ids = [int(pid) for pid in self.carrito.keys()]
        productos = Producto.objects.filter(id__in=ids, activo=True).select_related("categoria")
        productos_por_id = {p.id: p for p in productos}

        resultado = []
        cambiado = False
        for pid_str, cantidad in list(self.carrito.items()):
            producto = productos_por_id.get(int(pid_str))
            if producto is None:
                del self.carrito[pid_str]
                cambiado = True
                continue
            if cantidad > producto.stock:
                cantidad = max(producto.stock, 0)
                if cantidad == 0:
                    del self.carrito[pid_str]
                else:
                    self.carrito[pid_str] = cantidad
                cambiado = True
            if cantidad <= 0:
                continue
            resultado.append(
                {
                    "producto": producto,
                    "cantidad": cantidad,
                    "subtotal": producto.precio * cantidad,
                }
            )

        if cambiado:
            self._guardar()
        return resultado

    def total(self) -> Decimal:
        return sum((item["subtotal"] for item in self.items()), Decimal("0"))

    def cantidad_items(self) -> int:
        return sum(self.carrito.values())

    def __len__(self):
        return len(self.carrito)
