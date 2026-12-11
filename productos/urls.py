from django.urls import path

from . import api_views, views

urlpatterns = [
    path("", views.index, name="index"),
    path("productos/", views.productos, name="productos"),
    path("api/login/", api_views.api_login, name="api_login"),
    path("api/logout/", api_views.api_logout, name="api_logout"),
    path("api/pedidos/lista/", api_views.api_pedidos, name="api_pedidos"),
    # API móvil
    path("api/productos/", api_views.api_productos, name="api_productos"),
    path("api/pedidos/", api_views.api_crear_pedido, name="api_crear_pedido"),
    # Carrito
    path("carrito/", views.carrito_view, name="carrito"),
    path("agregar-al-carrito/<int:producto_id>/", views.agregar_al_carrito, name="agregar_al_carrito"),
    path("eliminar-del-carrito/<int:producto_id>/", views.eliminar_del_carrito, name="eliminar_del_carrito"),
    # Checkout
    path("checkout/", views.checkout, name="checkout"),
    path("pedido/<int:pedido_id>/confirmacion/", views.confirmacion_pedido, name="confirmacion_pedido"),
    # Cuenta
    path("register/", views.register_view, name="register"),
    path("mis-pedidos/", views.mis_pedidos, name="mis_pedidos"),
    path("mis-pedidos/<int:pedido_id>/", views.pedido_detalle, name="pedido_detalle"),
    # Panel de administración (staff)
    path("panel/", views.panel_admin, name="panel_admin"),
    path("panel/productos/", views.productos_admin, name="productos_admin"),
    path("panel/productos/nuevo/", views.producto_form_view, name="producto_nuevo"),
    path("panel/productos/<int:producto_id>/editar/", views.producto_form_view, name="producto_editar"),
    path("panel/productos/<int:producto_id>/eliminar/", views.producto_eliminar, name="producto_eliminar"),
    path("panel/pedidos/", views.pedidos_admin, name="pedidos_admin"),
    path("panel/pedidos/<int:pedido_id>/estado/", views.pedido_actualizar_estado, name="pedido_actualizar_estado"),
    # PWA y aviso de pedidos nuevos
    path("manifest.webmanifest", views.manifest, name="manifest"),
    path("sw.js", views.service_worker, name="service_worker"),
    path("sin-conexion/", views.sin_conexion, name="sin_conexion"),
    path("panel/api/pedidos-nuevos/", views.api_pedidos_nuevos, name="api_pedidos_nuevos"),
    # Páginas institucionales
    path("quienes-somos/", views.quienes_somos, name="quienes_somos"),
    path("contacto/", views.contacto, name="contacto"),
    path("puntos-de-venta/", views.puntos_venta, name="puntos_venta"),
]