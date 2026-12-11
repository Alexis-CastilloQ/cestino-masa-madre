from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth import login as auth_login
from django.db import transaction
from django.db.models import Q
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET
from django.contrib.staticfiles import finders
from django.templatetags.static import static
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme

from .cart import Carrito
from .forms import CheckoutForm, ProductoForm, RegistroForm
from .models import Categoria, DetallePedido, Pedido, Producto


# ---------------------------------------------------------------------------
# Catálogo público (HU01)
# ---------------------------------------------------------------------------

def index(request):
    productos = Producto.objects.filter(activo=True).select_related("categoria")

    categoria_id = request.GET.get("categoria")
    if categoria_id:
        productos = productos.filter(categoria_id=categoria_id)

    busqueda = request.GET.get("q", "").strip()
    if busqueda:
        productos = productos.filter(
            Q(nombre__icontains=busqueda) | Q(descripcion__icontains=busqueda)
        )

    categorias = Categoria.objects.all()
    carrito = Carrito(request)

    return render(
        request,
        "productos/index.html",
        {
            "productos": productos,
            "categorias": categorias,
            "categoria_seleccionada": int(categoria_id) if categoria_id else None,
            "busqueda": busqueda,
            "carrito_cantidad": carrito.cantidad_items(),
        },
    )


# Se mantiene por compatibilidad con la ruta /productos/ (alias del catálogo).
def productos(request):
    return index(request)


# ---------------------------------------------------------------------------
# Carrito de compras (HU02)
# ---------------------------------------------------------------------------

def agregar_al_carrito(request, producto_id):
    producto = get_object_or_404(Producto, id=producto_id, activo=True)
    cantidad = 1
    if request.method == "POST":
        try:
            cantidad = max(int(request.POST.get("cantidad", 1)), 1)
        except ValueError:
            cantidad = 1

    carrito = Carrito(request)
    ok, cantidad_final, mensaje = carrito.agregar(producto, cantidad)

    if not ok:
        messages.error(request, mensaje)
    elif mensaje:
        messages.warning(request, mensaje)
    else:
        messages.success(request, f'"{producto.nombre}" se agregó al carrito.')

    siguiente = request.POST.get("next") or request.GET.get("next")
    # Solo se redirige a rutas del propio sitio (evita redirección abierta).
    if siguiente and url_has_allowed_host_and_scheme(
        siguiente, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ):
        return redirect(siguiente)
    return redirect("index")


def carrito_view(request):
    carrito = Carrito(request)

    if request.method == "POST":
        for clave, valor in request.POST.items():
            if clave.startswith("cantidad_"):
                producto_id = clave.replace("cantidad_", "")
                producto = Producto.objects.filter(id=producto_id).first()
                if producto:
                    try:
                        nueva_cantidad = int(valor)
                    except ValueError:
                        continue
                    _, mensaje = carrito.actualizar_cantidad(producto, nueva_cantidad)
                    if mensaje:
                        messages.warning(request, mensaje)
        messages.success(request, "Carrito actualizado.")
        return redirect("carrito")

    return render(
        request,
        "productos/carrito.html",
        {"items": carrito.items(), "total": carrito.total()},
    )


def eliminar_del_carrito(request, producto_id):
    producto = get_object_or_404(Producto, id=producto_id)
    Carrito(request).eliminar(producto)
    messages.info(request, f'"{producto.nombre}" se eliminó del carrito.')
    return redirect("carrito")


# ---------------------------------------------------------------------------
# Checkout (HU03) - permite compra como invitado
# ---------------------------------------------------------------------------

def checkout(request):
    carrito = Carrito(request)
    cantidades_antes = dict(carrito.carrito)
    items = carrito.items()

    if not items:
        messages.warning(request, "Tu carrito está vacío.")
        return redirect("carrito")

    if dict(carrito.carrito) != cantidades_antes:
        # El stock cambió desde que se armó el carrito: se ajustó la cantidad
        # y se pide al cliente revisar antes de confirmar.
        messages.warning(
            request,
            "El stock de algunos productos cambió y ajustamos las cantidades de tu carrito. Revísalo antes de confirmar.",
        )
        return redirect("carrito")

    datos_iniciales = {}
    if request.user.is_authenticated:
        datos_iniciales = {
            "nombre_cliente": request.user.get_full_name() or request.user.username,
            "email_cliente": request.user.email,
        }

    if request.method == "POST":
        form = CheckoutForm(request.POST)
        if form.is_valid():
            # Se re-valida el stock justo antes de confirmar, por si cambió
            # mientras el cliente completaba el formulario.
            for item in items:
                item["producto"].refresh_from_db()
                if item["cantidad"] > item["producto"].stock:
                    messages.error(
                        request,
                        f'Stock insuficiente para "{item["producto"].nombre}". '
                        f'Disponible: {item["producto"].stock}.',
                    )
                    return redirect("carrito")

            with transaction.atomic():
                tipo_entrega = form.cleaned_data["tipo_entrega"]
                zona_despacho = form.cleaned_data.get("zona_despacho", "")
                costo_despacho = Pedido.COSTO_DESPACHO if tipo_entrega == "despacho" else 0

                pedido = Pedido.objects.create(
                    usuario=request.user if request.user.is_authenticated else None,
                    nombre_cliente=form.cleaned_data["nombre_cliente"],
                    email_cliente=form.cleaned_data["email_cliente"],
                    telefono=form.cleaned_data["telefono"],
                    tipo_entrega=tipo_entrega,
                    zona_despacho=zona_despacho if tipo_entrega == "despacho" else "",
                    direccion=form.cleaned_data["direccion"] if tipo_entrega == "despacho" else "",
                    costo_despacho=costo_despacho,
                    estado="confirmado",
                )
                for item in items:
                    producto = item["producto"]
                    DetallePedido.objects.create(
                        pedido=pedido,
                        producto=producto,
                        nombre_producto=producto.nombre,
                        cantidad=item["cantidad"],
                        precio_unitario=producto.precio,
                    )
                    producto.stock -= item["cantidad"]
                    producto.save(update_fields=["stock"])
                pedido.recalcular_total()

            carrito.vaciar()
            messages.success(
                request,
                "Se ha enviado un correo de confirmación a tu email (simulado).",
            )
            return redirect("confirmacion_pedido", pedido_id=pedido.id)
    else:
        form = CheckoutForm(initial=datos_iniciales)

    return render(
        request,
        "productos/checkout.html",
        {"form": form, "items": items, "total": carrito.total(), "costo_despacho": Pedido.COSTO_DESPACHO},
    )


def confirmacion_pedido(request, pedido_id):
    pedido = get_object_or_404(Pedido, id=pedido_id)
    if pedido.usuario and pedido.usuario != request.user:
        # Un pedido de un cliente registrado no debe mostrarse a otra sesión.
        return redirect("index")
    return render(request, "productos/confirmacion.html", {"pedido": pedido})


# ---------------------------------------------------------------------------
# Cuenta de usuario (HU04, HU05)
# ---------------------------------------------------------------------------

def register_view(request):
    if request.method == "POST":
        form = RegistroForm(request.POST)
        if form.is_valid():
            user = form.save()
            auth_login(request, user)
            messages.success(request, f"¡Bienvenido/a, {user.username}! Tu cuenta fue creada correctamente.")
            return redirect("index")
    else:
        form = RegistroForm()
    return render(request, "productos/register.html", {"form": form})


@login_required
def mis_pedidos(request):
    pedidos = Pedido.objects.filter(usuario=request.user).prefetch_related("detalles")
    return render(request, "productos/mis_pedidos.html", {"pedidos": pedidos})


@login_required
def pedido_detalle(request, pedido_id):
    pedido = get_object_or_404(Pedido, id=pedido_id, usuario=request.user)
    return render(request, "productos/pedido_detalle.html", {"pedido": pedido})


# ---------------------------------------------------------------------------
# Panel de administración (HU06, HU07) - solo staff
# ---------------------------------------------------------------------------

@staff_member_required
def panel_admin(request):
    productos_stock_bajo = Producto.objects.filter(
        activo=True, stock__gt=0, stock__lte=Producto.STOCK_BAJO_UMBRAL
    )
    productos_sin_stock = Producto.objects.filter(activo=True, stock=0)
    pedidos_recientes = Pedido.objects.all()[:10]
    return render(
        request,
        "productos/panel_admin.html",
        {
            "total_productos": Producto.objects.count(),
            "total_pedidos": Pedido.objects.count(),
            "productos_stock_bajo": productos_stock_bajo,
            "productos_sin_stock": productos_sin_stock,
            "pedidos_recientes": pedidos_recientes,
            "umbral": Producto.STOCK_BAJO_UMBRAL,
        },
    )


@staff_member_required
def productos_admin(request):
    productos_qs = Producto.objects.select_related("categoria").all()
    return render(
        request,
        "productos/productos_admin.html",
        {"productos": productos_qs, "umbral": Producto.STOCK_BAJO_UMBRAL},
    )


@staff_member_required
def producto_form_view(request, producto_id=None):
    producto = get_object_or_404(Producto, id=producto_id) if producto_id else None

    if request.method == "POST":
        form = ProductoForm(request.POST, request.FILES, instance=producto)

        if request.POST.get("nueva_categoria"):
            nueva_cat, _ = Categoria.objects.get_or_create(nombre=request.POST["nueva_categoria"].strip())
            request.POST = request.POST.copy()
            request.POST["categoria"] = nueva_cat.id
            form = ProductoForm(request.POST, request.FILES, instance=producto)

        if form.is_valid():
            producto = form.save()
            verbo = "actualizado" if producto_id else "creado"
            messages.success(request, f'Producto "{producto.nombre}" {verbo} correctamente.')
            return redirect("productos_admin")
    else:
        form = ProductoForm(instance=producto)

    return render(
        request,
        "productos/producto_form.html",
        {"form": form, "producto": producto, "categorias": Categoria.objects.all()},
    )


@staff_member_required
def producto_eliminar(request, producto_id):
    producto = get_object_or_404(Producto, id=producto_id)
    if request.method == "POST":
        if producto.detalles.exists():
            # No se borra físicamente si ya tiene pedidos asociados,
            # para no perder el historial: se marca como inactivo.
            producto.activo = False
            producto.save(update_fields=["activo"])
            messages.info(
                request,
                f'"{producto.nombre}" tiene pedidos asociados; se marcó como inactivo en vez de eliminarlo.',
            )
        else:
            producto.delete()
            messages.success(request, "Producto eliminado.")
    return redirect("productos_admin")


@staff_member_required
def pedidos_admin(request):
    pedidos = Pedido.objects.prefetch_related("detalles").all()
    return render(request, "productos/pedidos_admin.html", {"pedidos": pedidos, "estados": Pedido.ESTADO_CHOICES})


@staff_member_required
def pedido_actualizar_estado(request, pedido_id):
    pedido = get_object_or_404(Pedido, id=pedido_id)
    if request.method == "POST":
        nuevo_estado = request.POST.get("estado")
        if nuevo_estado in dict(Pedido.ESTADO_CHOICES):
            pedido.estado = nuevo_estado
            campos = ["estado"]
            if nuevo_estado == "preparando" and pedido.fecha_preparacion is None:
                pedido.fecha_preparacion = timezone.now()
                campos.append("fecha_preparacion")
            pedido.save(update_fields=campos)
            messages.success(request, f"Pedido #{pedido.id} actualizado a '{pedido.get_estado_display()}'.")
    return redirect("pedidos_admin")


# ---------------------------------------------------------------------------
# Páginas institucionales (contenido fijo, sin modelo propio)
# ---------------------------------------------------------------------------

def quienes_somos(request):
    return render(request, "productos/quienes_somos.html")


def contacto(request):
    return render(request, "productos/contacto.html")


def puntos_venta(request):
    return render(request, "productos/puntos_venta.html")


# ---------------------------------------------------------------------------
# PWA (app instalable) y aviso de pedidos nuevos
# ---------------------------------------------------------------------------

@require_GET
def manifest(request):
    """Manifiesto de la app web instalable (nombre, íconos y pantalla de inicio)."""
    datos = {
        "name": "Cestino Masa Madre",
        "short_name": "Cestino",
        "description": "Pedidos en línea de Cestino Masa Madre y panel de pedidos para el personal.",
        "lang": "es-CL",
        "start_url": "/?origen=pwa",
        "scope": "/",
        "display": "standalone",
        "background_color": "#f7efdd",
        "theme_color": "#2b1b12",
        "icons": [
            {"src": static("pwa/icon-192.png"), "sizes": "192x192", "type": "image/png", "purpose": "any"},
            {"src": static("pwa/icon-512.png"), "sizes": "512x512", "type": "image/png", "purpose": "any"},
            {"src": static("pwa/icon-maskable-512.png"), "sizes": "512x512", "type": "image/png", "purpose": "maskable"},
        ],
        "shortcuts": [
            {"name": "Pedidos (personal)", "short_name": "Pedidos", "url": "/panel/pedidos/"},
            {"name": "Catálogo", "short_name": "Catálogo", "url": "/productos/"},
        ],
    }
    resp = JsonResponse(datos, json_dumps_params={"ensure_ascii": False})
    resp["Content-Type"] = "application/manifest+json"
    return resp


@require_GET
def service_worker(request):
    """Entrega el service worker desde la raíz para que su alcance sea todo el sitio."""
    ruta = finders.find("pwa/sw.js")
    with open(ruta, encoding="utf-8") as f:
        codigo = f.read()
    resp = HttpResponse(codigo, content_type="application/javascript; charset=utf-8")
    resp["Service-Worker-Allowed"] = "/"
    resp["Cache-Control"] = "no-cache"
    return resp


@require_GET
def sin_conexion(request):
    return render(request, "productos/sin_conexion.html")


@staff_member_required
@require_GET
@never_cache
def api_pedidos_nuevos(request):
    """JSON con los pedidos creados después del id indicado (solo personal autorizado).

    Sin el parámetro ``desde`` solo devuelve el último id (punto de partida).
    """
    ultimo = Pedido.objects.order_by("-id").values_list("id", flat=True).first() or 0
    nuevos = []
    desde = request.GET.get("desde")
    if desde is not None:
        try:
            desde_id = int(desde)
        except ValueError:
            return JsonResponse({"error": "desde debe ser un entero"}, status=400)
        for p in Pedido.objects.filter(id__gt=desde_id).order_by("id")[:20]:
            nuevos.append({
                "id": p.id,
                "cliente": p.nombre_cliente,
                "total": "$" + f"{int(p.total):,}".replace(",", "."),
                "entrega": p.get_tipo_entrega_display(),
            })
    return JsonResponse({"ultimo_id": ultimo, "nuevos": nuevos})
