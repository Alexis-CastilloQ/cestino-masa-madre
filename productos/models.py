from django.conf import settings
from django.db import models
from django.core.validators import MinValueValidator


class Categoria(models.Model):
    nombre = models.CharField(max_length=60, unique=True)

    class Meta:
        verbose_name_plural = "Categorías"
        ordering = ["nombre"]

    def __str__(self):
        return self.nombre


class Producto(models.Model):
    STOCK_BAJO_UMBRAL = 5

    nombre = models.CharField(max_length=100)
    descripcion = models.TextField(blank=True)
    precio = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    stock = models.PositiveIntegerField(default=0)
    categoria = models.ForeignKey(
        Categoria, on_delete=models.SET_NULL, null=True, blank=True, related_name="productos"
    )
    imagen = models.ImageField(upload_to="imagenes_productos/", blank=True, null=True)
    activo = models.BooleanField(default=True)
    creado = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["nombre"]

    def __str__(self):
        return self.nombre

    @property
    def sin_stock(self):
        return self.stock <= 0

    @property
    def stock_bajo(self):
        return 0 < self.stock <= self.STOCK_BAJO_UMBRAL


class Pedido(models.Model):
    ESTADO_CHOICES = [
        ("confirmado", "Confirmado"),
        ("preparando", "En preparación"),
        ("enviado", "Enviado"),
        ("entregado", "Entregado"),
        ("cancelado", "Cancelado"),
    ]

    TIPO_ENTREGA_CHOICES = [
        ("retiro", "Retiro"),
        ("despacho", "Despacho"),
    ]

    ZONA_DESPACHO_CHOICES = [
        ("san_miguel", "San Miguel"),
        ("nunoa", "Ñuñoa"),
        ("la_reina", "La Reina"),
    ]

    COSTO_DESPACHO = 4000

    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="pedidos"
    )
    nombre_cliente = models.CharField(max_length=120)
    email_cliente = models.EmailField(blank=True)
    telefono = models.CharField(max_length=20)
    tipo_entrega = models.CharField(max_length=10, choices=TIPO_ENTREGA_CHOICES, default="retiro")
    zona_despacho = models.CharField(max_length=20, choices=ZONA_DESPACHO_CHOICES, blank=True)
    direccion = models.CharField(max_length=200, blank=True)
    costo_despacho = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    total = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    estado = models.CharField(max_length=15, choices=ESTADO_CHOICES, default="confirmado")
    fecha = models.DateTimeField(auto_now_add=True)
    # Se completa la primera vez que el pedido pasa a "En preparación"; permite
    # medir el tiempo de atención (KPI) sin depender de registros manuales.
    fecha_preparacion = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-fecha"]

    def __str__(self):
        return f"Pedido #{self.pk} - {self.nombre_cliente}"

    def recalcular_total(self):
        subtotal_productos = sum(d.subtotal() for d in self.detalles.all())
        self.total = subtotal_productos + self.costo_despacho
        self.save(update_fields=["total"])
        return self.total


class DetallePedido(models.Model):
    pedido = models.ForeignKey(Pedido, on_delete=models.CASCADE, related_name="detalles")
    producto = models.ForeignKey(Producto, on_delete=models.SET_NULL, null=True, related_name="detalles")
    nombre_producto = models.CharField(max_length=100)  # copia histórica, sobrevive si el producto se borra
    cantidad = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    precio_unitario = models.DecimalField(max_digits=10, decimal_places=2)

    def subtotal(self):
        return self.cantidad * self.precio_unitario

    def __str__(self):
        return f"{self.cantidad} x {self.nombre_producto}"
