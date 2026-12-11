"""
Pruebas automatizadas del prototipo Cestino Masa Madre.

Cada clase se asocia a una o más historias de usuario (HU01-HU07) y a los
casos de prueba (CP-xx) del Plan de Pruebas del informe de la Unidad 2.
Ejecutar con:  python manage.py test
"""
from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Categoria, DetallePedido, Pedido, Producto


class BaseTestCase(TestCase):
    def setUp(self):
        self.cat = Categoria.objects.create(nombre="Panes de Molde Integrales")
        self.p1 = Producto.objects.create(
            nombre="Pan Molde Integral", precio=5200, stock=10, categoria=self.cat
        )
        self.p2 = Producto.objects.create(
            nombre="Ciabatta Blanca", precio=3750, stock=3, categoria=self.cat
        )
        self.agotado = Producto.objects.create(nombre="Agotado", precio=1000, stock=0)

    def agregar(self, producto, cantidad=1):
        return self.client.post(
            reverse("agregar_al_carrito", args=[producto.id]), {"cantidad": cantidad}
        )

    def datos_checkout(self, **extra):
        datos = {
            "nombre_cliente": "Cliente Prueba",
            "email_cliente": "cliente@example.com",
            "telefono": "+56 9 1234 5678",
            "tipo_entrega": "retiro",
        }
        datos.update(extra)
        return datos


class CatalogoTests(BaseTestCase):  # HU01
    def test_cp01_catalogo_muestra_productos_y_precio(self):
        r = self.client.get(reverse("index"))
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "Pan Molde Integral")
        self.assertContains(r, "5.200")

    def test_cp02_filtro_por_categoria(self):
        otra = Categoria.objects.create(nombre="Ciabattas")
        Producto.objects.create(nombre="Ciabatta Multisemillas", precio=3990, stock=5, categoria=otra)
        r = self.client.get(reverse("index"), {"categoria": otra.id})
        self.assertContains(r, "Ciabatta Multisemillas")
        self.assertNotContains(r, "Pan Molde Integral")

    def test_cp03_busqueda_por_nombre(self):
        r = self.client.get(reverse("index"), {"q": "ciabatta"})
        self.assertContains(r, "Ciabatta Blanca")
        self.assertNotContains(r, "Pan Molde Integral")

    def test_cp04_producto_inactivo_no_se_muestra(self):
        self.p1.activo = False
        self.p1.save()
        r = self.client.get(reverse("index"))
        self.assertNotContains(r, "Pan Molde Integral")

    def test_cp31_umbral_stock_bajo(self):
        self.assertTrue(self.p2.stock_bajo)
        self.assertFalse(self.p1.stock_bajo)
        self.assertTrue(self.agotado.sin_stock)


class CarritoTests(BaseTestCase):  # HU02
    def test_cp05_agregar_producto(self):
        self.agregar(self.p1, 2)
        r = self.client.get(reverse("carrito"))
        self.assertContains(r, "Pan Molde Integral")
        self.assertEqual(r.context["total"], Decimal("10400"))

    def test_cp06_no_supera_stock(self):
        self.agregar(self.p2, 99)
        items = self.client.get(reverse("carrito")).context["items"]
        self.assertEqual(items[0]["cantidad"], 3)

    def test_cp07_producto_sin_stock_no_se_agrega(self):
        self.agregar(self.agotado, 1)
        items = self.client.get(reverse("carrito")).context["items"]
        self.assertEqual(len(items), 0)

    def test_cp08_actualizar_y_eliminar(self):
        self.agregar(self.p1, 2)
        self.client.post(reverse("carrito"), {f"cantidad_{self.p1.id}": 4})
        items = self.client.get(reverse("carrito")).context["items"]
        self.assertEqual(items[0]["cantidad"], 4)
        self.client.get(reverse("eliminar_del_carrito", args=[self.p1.id]))
        self.assertEqual(len(self.client.get(reverse("carrito")).context["items"]), 0)

    def test_cp09_carrito_persiste_entre_paginas(self):
        self.agregar(self.p1, 1)
        self.client.get(reverse("quienes_somos"))
        self.assertEqual(len(self.client.get(reverse("carrito")).context["items"]), 1)

    def test_cp10_redireccion_abierta_bloqueada(self):
        r = self.client.post(
            reverse("agregar_al_carrito", args=[self.p1.id]),
            {"cantidad": 1, "next": "https://sitio-malicioso.example/"},
        )
        self.assertRedirects(r, reverse("index"), fetch_redirect_response=False)


class CheckoutTests(BaseTestCase):  # HU03
    def test_cp11_checkout_con_carrito_vacio_redirige(self):
        r = self.client.get(reverse("checkout"))
        self.assertRedirects(r, reverse("carrito"))

    def test_cp12_retiro_sin_costo_y_descuenta_stock(self):
        self.agregar(self.p1, 2)
        r = self.client.post(reverse("checkout"), self.datos_checkout())
        pedido = Pedido.objects.get()
        self.assertRedirects(r, reverse("confirmacion_pedido", args=[pedido.id]))
        self.assertEqual(pedido.costo_despacho, 0)
        self.assertEqual(pedido.total, Decimal("10400"))
        self.p1.refresh_from_db()
        self.assertEqual(self.p1.stock, 8)

    def test_cp13_despacho_suma_4000(self):
        self.agregar(self.p1, 1)
        self.client.post(
            reverse("checkout"),
            self.datos_checkout(tipo_entrega="despacho", zona_despacho="nunoa", direccion="Av. Irarrázaval 1000"),
        )
        pedido = Pedido.objects.get()
        self.assertEqual(pedido.costo_despacho, Decimal("4000"))
        self.assertEqual(pedido.total, Decimal("9200"))

    def test_cp14_despacho_exige_zona_y_direccion(self):
        self.agregar(self.p1, 1)
        r = self.client.post(reverse("checkout"), self.datos_checkout(tipo_entrega="despacho"))
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.context["form"].errors.get("zona_despacho"))
        self.assertTrue(r.context["form"].errors.get("direccion"))
        self.assertEqual(Pedido.objects.count(), 0)

    def test_cp15_comuna_fuera_de_cobertura_rechazada(self):
        self.agregar(self.p1, 1)
        r = self.client.post(
            reverse("checkout"),
            self.datos_checkout(tipo_entrega="despacho", zona_despacho="providencia", direccion="X 1"),
        )
        self.assertTrue(r.context["form"].errors.get("zona_despacho"))
        self.assertEqual(Pedido.objects.count(), 0)

    def test_cp16_telefono_invalido(self):
        self.agregar(self.p1, 1)
        r = self.client.post(reverse("checkout"), self.datos_checkout(telefono="abc"))
        self.assertTrue(r.context["form"].errors.get("telefono"))

    def test_cp17_stock_insuficiente_al_confirmar(self):
        self.agregar(self.p2, 3)
        Producto.objects.filter(pk=self.p2.pk).update(stock=1)  # otro cliente compró antes
        r = self.client.post(reverse("checkout"), self.datos_checkout())
        self.assertRedirects(r, reverse("carrito"))
        self.assertEqual(Pedido.objects.count(), 0)

    def test_cp18_historial_conserva_precio_y_nombre(self):
        self.agregar(self.p1, 1)
        self.client.post(reverse("checkout"), self.datos_checkout())
        self.p1.precio = 9999
        self.p1.save()
        d = DetallePedido.objects.get()
        self.assertEqual(d.precio_unitario, Decimal("5200"))
        self.assertEqual(d.nombre_producto, "Pan Molde Integral")


class CuentaTests(BaseTestCase):  # HU04, HU05
    def test_cp19_registro_valido_inicia_sesion(self):
        r = self.client.post(
            reverse("register"),
            {"username": "ana", "email": "ana@example.com", "password1": "ClaveSegura#2026", "password2": "ClaveSegura#2026"},
        )
        self.assertRedirects(r, reverse("index"))
        self.assertTrue(User.objects.filter(username="ana").exists())
        self.assertNotEqual(User.objects.get(username="ana").password, "ClaveSegura#2026")

    def test_cp20_correo_duplicado_rechazado(self):
        User.objects.create_user("uno", "dup@example.com", "x12345678!")
        r = self.client.post(
            reverse("register"),
            {"username": "dos", "email": "DUP@example.com", "password1": "ClaveSegura#2026", "password2": "ClaveSegura#2026"},
        )
        self.assertEqual(r.status_code, 200)
        self.assertFalse(User.objects.filter(username="dos").exists())

    def test_cp21_mis_pedidos_requiere_login(self):
        r = self.client.get(reverse("mis_pedidos"))
        self.assertEqual(r.status_code, 302)
        self.assertIn("login", r.url)

    def test_cp22_cliente_no_ve_pedidos_ajenos(self):
        u1 = User.objects.create_user("u1", "u1@example.com", "x12345678!")
        u2 = User.objects.create_user("u2", "u2@example.com", "x12345678!")
        ped = Pedido.objects.create(usuario=u1, nombre_cliente="U1", telefono="123456", total=1000)
        self.client.force_login(u2)
        self.assertEqual(self.client.get(reverse("pedido_detalle", args=[ped.id])).status_code, 404)
        self.client.force_login(u1)
        self.assertEqual(self.client.get(reverse("pedido_detalle", args=[ped.id])).status_code, 200)


class PanelAdminTests(BaseTestCase):  # HU06, HU07
    def setUp(self):
        super().setUp()
        self.staff = User.objects.create_user("admin", "a@example.com", "x12345678!", is_staff=True)
        self.cliente = User.objects.create_user("cli", "c@example.com", "x12345678!")

    def test_cp23_panel_bloqueado_para_no_staff(self):
        for usuario in (None, self.cliente):
            if usuario:
                self.client.force_login(usuario)
            for nombre in ("panel_admin", "productos_admin", "pedidos_admin"):
                r = self.client.get(reverse(nombre))
                self.assertEqual(r.status_code, 302, nombre)
                self.assertIn("login", r.url)

    def test_cp24_staff_ve_alertas_de_stock(self):
        self.client.force_login(self.staff)
        r = self.client.get(reverse("panel_admin"))
        self.assertEqual(r.status_code, 200)
        self.assertIn(self.p2, r.context["productos_stock_bajo"])
        self.assertIn(self.agotado, r.context["productos_sin_stock"])

    def test_cp25_crear_producto(self):
        self.client.force_login(self.staff)
        r = self.client.post(
            reverse("producto_nuevo"),
            {"nombre": "Pan Nuevo", "descripcion": "x", "precio": "4500", "stock": 7, "categoria": self.cat.id, "activo": "on"},
        )
        self.assertRedirects(r, reverse("productos_admin"))
        self.assertTrue(Producto.objects.filter(nombre="Pan Nuevo").exists())

    def test_cp26_precio_o_stock_negativos_rechazados(self):
        self.client.force_login(self.staff)
        r = self.client.post(
            reverse("producto_nuevo"),
            {"nombre": "Malo", "precio": "-1", "stock": -5, "activo": "on"},
        )
        self.assertEqual(r.status_code, 200)
        self.assertFalse(Producto.objects.filter(nombre="Malo").exists())

    def test_cp27_producto_con_pedidos_se_desactiva_no_se_borra(self):
        ped = Pedido.objects.create(nombre_cliente="X", telefono="123456", total=5200)
        DetallePedido.objects.create(pedido=ped, producto=self.p1, nombre_producto="Pan Molde Integral", cantidad=1, precio_unitario=5200)
        self.client.force_login(self.staff)
        self.client.post(reverse("producto_eliminar", args=[self.p1.id]))
        self.p1.refresh_from_db()
        self.assertFalse(self.p1.activo)

    def test_cp28_cambiar_estado_pedido(self):
        ped = Pedido.objects.create(nombre_cliente="X", telefono="123456", total=5200)
        self.client.force_login(self.staff)
        self.client.post(reverse("pedido_actualizar_estado", args=[ped.id]), {"estado": "preparando"})
        ped.refresh_from_db()
        self.assertEqual(ped.estado, "preparando")

    def test_cp29_estado_invalido_se_ignora(self):
        ped = Pedido.objects.create(nombre_cliente="X", telefono="123456", total=5200)
        self.client.force_login(self.staff)
        self.client.post(reverse("pedido_actualizar_estado", args=[ped.id]), {"estado": "hackeado"})
        ped.refresh_from_db()
        self.assertEqual(ped.estado, "confirmado")


class PaginasInstitucionalesTests(TestCase):
    def test_cp30_paginas_publicas_responden_200(self):
        for nombre in ("index", "quienes_somos", "contacto", "puntos_venta", "carrito", "register"):
            self.assertEqual(self.client.get(reverse(nombre)).status_code, 200, nombre)


class KpiTests(BaseTestCase):
    def test_cp32_registra_fecha_de_preparacion_una_sola_vez(self):
        staff = User.objects.create_user("adm", "adm@example.com", "x12345678!", is_staff=True)
        ped = Pedido.objects.create(nombre_cliente="X", telefono="123456", total=5200)
        self.client.force_login(staff)
        self.assertIsNone(ped.fecha_preparacion)
        self.client.post(reverse("pedido_actualizar_estado", args=[ped.id]), {"estado": "preparando"})
        ped.refresh_from_db()
        primera = ped.fecha_preparacion
        self.assertIsNotNone(primera)
        self.client.post(reverse("pedido_actualizar_estado", args=[ped.id]), {"estado": "enviado"})
        ped.refresh_from_db()
        self.assertEqual(ped.fecha_preparacion, primera)


class PWAYAvisosTests(BaseTestCase):
    """App instalable (PWA) y aviso de pedidos nuevos para el personal."""

    def _pedido(self, nombre="Cliente", total=9950):
        return Pedido.objects.create(nombre_cliente=nombre, telefono="+56 9 1111 1111", total=total)

    def test_manifest_valido(self):
        r = self.client.get(reverse("manifest"))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r["Content-Type"], "application/manifest+json")
        d = r.json()
        self.assertEqual(d["display"], "standalone")
        self.assertEqual(d["scope"], "/")
        tamanos = {i["sizes"] for i in d["icons"]}
        self.assertTrue({"192x192", "512x512"} <= tamanos)

    def test_service_worker_desde_la_raiz(self):
        r = self.client.get("/sw.js")
        self.assertEqual(r.status_code, 200)
        self.assertIn("javascript", r["Content-Type"])
        self.assertEqual(r["Service-Worker-Allowed"], "/")

    def test_pagina_sin_conexion(self):
        self.assertEqual(self.client.get(reverse("sin_conexion")).status_code, 200)

    def test_base_enlaza_el_manifest(self):
        self.assertContains(self.client.get(reverse("index")), 'rel="manifest"')

    def test_api_requiere_personal(self):
        url = reverse("api_pedidos_nuevos")
        self.assertEqual(self.client.get(url).status_code, 302)  # anonimo: va al login
        User.objects.create_user("cliente", password="x12345678")
        self.client.login(username="cliente", password="x12345678")
        self.assertEqual(self.client.get(url).status_code, 302)  # cliente sin perfil staff

    def test_api_punto_de_partida_y_pedidos_nuevos(self):
        User.objects.create_user("admin2", password="x12345678", is_staff=True)
        self.client.login(username="admin2", password="x12345678")
        url = reverse("api_pedidos_nuevos")
        self.assertEqual(self.client.get(url).json(), {"ultimo_id": 0, "nuevos": []})
        a = self._pedido("Ana")
        d = self.client.get(url).json()
        self.assertEqual(d["ultimo_id"], a.id)
        self.assertEqual(d["nuevos"], [])  # sin 'desde' no lista pedidos
        b = self._pedido("Beto", total=12500)
        d = self.client.get(url, {"desde": a.id}).json()
        self.assertEqual([n["id"] for n in d["nuevos"]], [b.id])
        self.assertEqual(d["nuevos"][0]["cliente"], "Beto")
        self.assertEqual(d["nuevos"][0]["total"], "$12.500")

    def test_api_desde_invalido(self):
        User.objects.create_user("admin3", password="x12345678", is_staff=True)
        self.client.login(username="admin3", password="x12345678")
        self.assertEqual(self.client.get(reverse("api_pedidos_nuevos"), {"desde": "abc"}).status_code, 400)

    def test_script_de_avisos_solo_para_personal(self):
        self.assertNotContains(self.client.get(reverse("index")), "data-poll-url")
        User.objects.create_user("admin4", password="x12345678", is_staff=True)
        self.client.login(username="admin4", password="x12345678")
        self.assertContains(self.client.get(reverse("index")), "data-poll-url")


class CargaDeCatalogoTests(TestCase):
    """seed_datos enlaza las fotos por nombre (sin duplicar archivos) y es repetible."""

    def test_seed_enlaza_fotos_y_es_repetible(self):
        import os
        from django.conf import settings
        from django.core.management import call_command

        carpeta = settings.MEDIA_ROOT / "imagenes_productos"
        antes = sorted(os.listdir(carpeta))
        call_command("seed_datos", verbosity=0)
        call_command("seed_datos", verbosity=0)
        self.assertEqual(sorted(os.listdir(carpeta)), antes)  # no crea archivos nuevos
        pan = Producto.objects.get(nombre="Pan Blanco")
        self.assertEqual(pan.imagen.name, "imagenes_productos/producto_pan_blanco.jpg")
        self.assertIn("1.050 g", pan.descripcion)
        self.assertIn("Contiene gluten", pan.descripcion)
        self.assertEqual(Producto.objects.filter(nombre="Pan Blanco").count(), 1)


class CheckoutScriptTests(BaseTestCase):
    """El script de la página de pago recibe números válidos (sin coma decimal)."""

    def test_script_del_checkout_con_numeros_validos(self):
        import re
        self.agregar(self.p1, 2)
        html = self.client.get(reverse("checkout")).content.decode()
        m = re.search(r"var subtotal = ([^;]+);", html)
        self.assertIsNotNone(m)
        self.assertRegex(m.group(1), r"^\d+(\.\d+)?$")
        self.assertEqual(float(m.group(1)), 10400.0)
        m2 = re.search(r"var costoDespacho = ([^;]+);", html)
        self.assertRegex(m2.group(1), r"^\d+(\.\d+)?$")
