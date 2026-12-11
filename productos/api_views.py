import json
from decimal import Decimal
from django.contrib.auth import authenticate, get_user_model, login, logout
from django.db import transaction
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_POST
from .models import DetallePedido, Pedido, Producto


@require_GET
def api_productos(request):
    productos = Producto.objects.filter(activo=True).select_related("categoria")
    data = []
    for p in productos:
        imagen_url = request.build_absolute_uri(p.imagen.url) if p.imagen else None
        data.append({
            "id": p.id,
            "nombre": p.nombre,
            "descripcion": p.descripcion,
            "precio": float(p.precio),
            "stock": p.stock,
            "sin_stock": p.sin_stock,
            "stock_bajo": p.stock_bajo,
            "categoria": p.categoria.nombre if p.categoria else None,
            "imagen_url": imagen_url,
        })
    return JsonResponse({"productos": data})


@csrf_exempt
@require_POST
def api_crear_pedido(request):
    try:
        payload = json.loads(request.body.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse({"error": "JSON inválido"}, status=400)

    items = payload.get("items") or []
    nombre_cliente = (payload.get("nombre_cliente") or "").strip()
    telefono = (payload.get("telefono") or "").strip()
    email_cliente = (payload.get("email_cliente") or "").strip()
    tipo_entrega = payload.get("tipo_entrega") or "retiro"
    zona_despacho = payload.get("zona_despacho") or ""
    direccion = (payload.get("direccion") or "").strip()

    if not items:
        return JsonResponse({"error": "El carrito está vacío"}, status=400)
    if not nombre_cliente or not telefono:
        return JsonResponse({"error": "Nombre y teléfono son obligatorios"}, status=400)
    if tipo_entrega not in dict(Pedido.TIPO_ENTREGA_CHOICES):
        return JsonResponse({"error": "Tipo de entrega inválido"}, status=400)
    if tipo_entrega == "despacho":
        if zona_despacho not in dict(Pedido.ZONA_DESPACHO_CHOICES):
            return JsonResponse({"error": "Zona de despacho inválida"}, status=400)
        if not direccion:
            return JsonResponse({"error": "Dirección obligatoria para despacho"}, status=400)

    User = get_user_model()
    usuario_id = payload.get("usuario_id")
    usuario_obj = (
        request.user
        if request.user.is_authenticated
        else (User.objects.filter(pk=usuario_id).first() if usuario_id else None)
    )

    try:
        with transaction.atomic():
            cantidades_por_id = {}
            for item in items:
                prod_id = item.get("producto_id")
                cantidad = int(item.get("cantidad", 0))
                if not prod_id or cantidad < 1:
                    return JsonResponse({"error": "Ítem o cantidad inválida"}, status=400)
                cantidades_por_id[prod_id] = cantidades_por_id.get(prod_id, 0) + cantidad

            productos_db = {
                p.id: p
                for p in Producto.objects.select_for_update().filter(
                    id__in=cantidades_por_id.keys(), activo=True
                )
            }

            if len(productos_db) != len(cantidades_por_id):
                return JsonResponse({"error": "Uno o más productos no existen o están inactivos"}, status=404)

            for prod_id, cant in cantidades_por_id.items():
                prod = productos_db[prod_id]
                if prod.stock < cant:
                    return JsonResponse(
                        {
                            "error": f"Stock insuficiente para {prod.nombre}. Disponible: {prod.stock}"
                        },
                        status=400,
                    )

            costo_despacho = Decimal(Pedido.COSTO_DESPACHO) if tipo_entrega == "despacho" else Decimal("0")
            pedido = Pedido.objects.create(
                usuario=usuario_obj,
                nombre_cliente=nombre_cliente,
                email_cliente=email_cliente,
                telefono=telefono,
                tipo_entrega=tipo_entrega,
                zona_despacho=zona_despacho if tipo_entrega == "despacho" else "",
                direccion=direccion if tipo_entrega == "despacho" else "",
                costo_despacho=costo_despacho,
            )

            for prod_id, cant in cantidades_por_id.items():
                prod = productos_db[prod_id]
                DetallePedido.objects.create(
                    pedido=pedido,
                    producto=prod,
                    nombre_producto=prod.nombre,
                    cantidad=cant,
                    precio_unitario=prod.precio,
                )
                prod.stock -= cant
                prod.save(update_fields=["stock"])

            total_final = pedido.recalcular_total()

        return JsonResponse(
            {
                "ok": True,
                "pedido_id": pedido.id,
                "estado": pedido.estado,
                "total": float(total_final),
            },
            status=201,
        )
    except ValueError:
        return JsonResponse({"error": "Cantidad inválida"}, status=400)


@csrf_exempt
@require_POST
def api_login(request):
    try:
        payload = json.loads(request.body.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse({"error": "JSON inválido"}, status=400)

    username = (payload.get("username") or "").strip()
    password = payload.get("password") or ""

    if not username or not password:
        return JsonResponse({"error": "Ingresa usuario y contraseña"}, status=400)

    user = authenticate(request, username=username, password=password)
    if user is None:
        return JsonResponse({"error": "Credenciales incorrectas"}, status=401)

    login(request, user)
    return JsonResponse({
        "ok": True,
        "usuario": {
            "id": user.id,
            "username": user.username,
            "email": user.email or "",
            "nombre_completo": user.get_full_name() or user.username,
            "is_staff": user.is_staff,
        },
    })


@csrf_exempt
@require_POST
def api_logout(request):
    logout(request)
    return JsonResponse({"ok": True})


@require_GET
def api_pedidos(request):
    usuario_id = request.GET.get("usuario_id")
    telefono = (request.GET.get("telefono") or "").strip()

    if request.user.is_authenticated:
        qs = Pedido.objects.filter(usuario=request.user)
    elif usuario_id:
        qs = Pedido.objects.filter(usuario_id=usuario_id)
    elif telefono:
        qs = Pedido.objects.filter(telefono=telefono)
    else:
        return JsonResponse({"pedidos": []})

    qs = qs.prefetch_related("detalles")[:30]
    pedidos_data = []
    for p in qs:
        pedidos_data.append({
            "id": p.id,
            "estado": p.estado,
            "estado_display": p.get_estado_display(),
            "tipo_entrega": p.tipo_entrega,
            "tipo_entrega_display": p.get_tipo_entrega_display(),
            "nombre_cliente": p.nombre_cliente,
            "telefono": p.telefono,
            "total": float(p.total),
            "fecha": p.fecha.strftime("%d/%m/%Y %H:%M"),
            "items": [
                {
                    "nombre": d.nombre_producto,
                    "cantidad": d.cantidad,
                    "subtotal": float(d.subtotal()),
                }
                for d in p.detalles.all()
            ],
        })

    return JsonResponse({"pedidos": pedidos_data})