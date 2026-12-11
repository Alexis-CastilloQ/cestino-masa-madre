from django.contrib.auth.models import User
from django.core.files import File
from django.core.management.base import BaseCommand
from django.conf import settings

from productos.models import Categoria, Producto

# ---------------------------------------------------------------------------
# CÓMO AGREGAR LAS FOTOS REALES DE CADA PRODUCTO
# ---------------------------------------------------------------------------
# Cada producto de abajo tiene un archivo de imagen propio en
# media/imagenes_productos/ (por ahora, un cartel "Foto pendiente" generado
# automáticamente). Para poner la foto real de un producto:
#
#   1. Consigue la foto (foto propia de la panadería, o de un banco de
#      imágenes gratuito - ver README.md).
#   2. Guárdala con el MISMO NOMBRE de archivo que aparece en el campo
#      "imagen" de ese producto más abajo (puede ser .jpg, .jpeg o .png).
#   3. Reemplaza el archivo dentro de media/imagenes_productos/.
#   4. Recarga la página del catálogo — no hace falta volver a correr
#      seed_datos ni tocar código.
#
# También puedes subir la foto directamente desde el panel de admin
# (Panel admin > Productos > Editar). Ver media/imagenes_productos/LEEME.txt
# para más detalle.
# ---------------------------------------------------------------------------


class Command(BaseCommand):
    help = "Carga el catálogo actual de Cestino Masa Madre (productos, precios y descripciones reales)."

    def handle(self, *args, **options):
        integrales, _ = Categoria.objects.get_or_create(nombre="Panes de Molde Integrales")
        blancos, _ = Categoria.objects.get_or_create(nombre="Panes de Molde Blancos")
        ciabattas, _ = Categoria.objects.get_or_create(nombre="Ciabattas")
        otros, _ = Categoria.objects.get_or_create(nombre="Otros")

        # Todo el catálogo es 100% masa madre, sin aditivos ni azúcar.
        productos_demo = [
            # --- Panes de Molde Integrales ---
            {
                "nombre": "Pan Molde Integral",
                "descripcion": (
                    "Elaborado con 100% harina integral de grano entero y sal de mar. "
                    "100% masa madre, sin aditivos, vegano. Peso aproximado: 1.050 g."
                ),
                "precio": 5200,
                "stock": 15,
                "categoria": integrales,
                "imagen": "producto_pan_molde_integral.jpg",
            },
            {
                "nombre": "Pan Molde Integral Multisemillas",
                "descripcion": (
                    "Elaborado con 100% harina integral de grano entero, sal de mar y semillas "
                    "activadas de zapallo, maravilla, linaza y chía. 100% masa madre, vegano. "
                    "Peso aproximado: 1.150 g."
                ),
                "precio": 5700,
                "stock": 10,
                "categoria": integrales,
                "imagen": "producto_pan_molde_integral_multisemillas.jpg",
            },
            {
                "nombre": "Pan Molde Integral Nueces",
                "descripcion": (
                    "Elaborado con 100% harina integral de grano entero, sal de mar y nueces de "
                    "temporada picadas. 100% masa madre, vegano. Peso aproximado: 1.100 g."
                ),
                "precio": 5990,
                "stock": 8,
                "categoria": integrales,
                "imagen": "producto_pan_molde_integral_nueces.jpg",
            },
            # --- Panes de Molde Blancos ---
            {
                "nombre": "Pan Blanco",
                "descripcion": (
                    "Elaborado con 80% harina de fuerza blanca y 20% harina integral de grano "
                    "entero, con sal de mar. 100% masa madre, vegano. Peso aproximado: 1.050 g."
                ),
                "precio": 5200,
                "stock": 20,
                "categoria": blancos,
                "imagen": "producto_pan_blanco.jpg",
            },
            {
                "nombre": "Pan Blanco Multisemillas",
                "descripcion": (
                    "Elaborado con 80% harina de fuerza blanca y 20% harina integral de grano "
                    "entero, sal de mar y semillas activadas de zapallo, maravilla, linaza y chía. "
                    "100% masa madre, vegano. Peso aproximado: 1.150 g."
                ),
                "precio": 5700,
                "stock": 12,
                "categoria": blancos,
                "imagen": "producto_pan_blanco_multisemillas.jpg",
            },
            {
                "nombre": "Pan Blanco Nueces",
                "descripcion": (
                    "Elaborado con 80% harina de fuerza blanca y 20% harina integral de grano "
                    "entero, sal de mar y nueces de temporada picadas. 100% masa madre, vegano. "
                    "Peso aproximado: 1.100 g."
                ),
                "precio": 5990,
                "stock": 4,  # stock bajo, para ver la alerta en el panel admin
                "categoria": blancos,
                "imagen": "producto_pan_blanco_nueces.jpg",
            },
            {
                "nombre": "Pan Blanco Cranberry Nueces",
                "descripcion": (
                    "Elaborado con 80% harina de fuerza blanca y 20% harina integral de grano "
                    "entero, sal de mar, nueces de temporada picadas y cranberries. 100% masa "
                    "madre, vegano. Peso aproximado: 1.100 g."
                ),
                "precio": 5990,
                "stock": 9,
                "categoria": blancos,
                "imagen": "producto_pan_blanco_cranberry_nueces.jpg",
            },
            # --- Ciabattas (packs de 2 unidades de 350 g c/u) ---
            {
                "nombre": "Ciabatta Blanca",
                "descripcion": (
                    "Elaborada con 100% harina blanca de fuerza, aceite de oliva extra virgen y "
                    "sal de mar. 100% masa madre. Pack de 2 unidades de 350 g c/u (700 g aprox)."
                ),
                "precio": 3750,
                "stock": 18,
                "categoria": ciabattas,
                "imagen": "producto_ciabatta_blanca.jpg",
            },
            {
                "nombre": "Ciabatta Multisemillas",
                "descripcion": (
                    "Elaborada con 100% harina blanca de fuerza, aceite de oliva extra virgen, "
                    "sal de mar y semillas activadas de zapallo, maravilla, linaza y chía. "
                    "100% masa madre. Pack de 2 unidades de 350 g c/u (700 g aprox)."
                ),
                "precio": 3990,
                "stock": 14,
                "categoria": ciabattas,
                "imagen": "producto_ciabatta_multisemillas.jpg",
            },
            {
                "nombre": "Ciabatta Ajo Mozzarella",
                "descripcion": (
                    "Elaborada con 100% harina blanca de fuerza, aceite de oliva extra virgen, "
                    "sal de mar, ajos asados, queso mozzarella y orégano. 100% masa madre. "
                    "Pack de 2 unidades de 350 g c/u (700 g aprox)."
                ),
                "precio": 4200,
                "stock": 11,
                "categoria": ciabattas,
                "imagen": "producto_ciabatta_ajo_mozzarella.jpg",
            },
            {
                "nombre": "Ciabatta Pesto Tomate Queso",
                "descripcion": (
                    "Elaborada con 100% harina blanca de fuerza, aceite de oliva extra virgen, "
                    "sal de mar, pesto, tomate y queso. 100% masa madre. Pack de 2 unidades de "
                    "350 g c/u (700 g aprox)."
                ),
                "precio": 4200,
                "stock": 0,  # sin stock, para probar el badge "Sin stock"
                "categoria": ciabattas,
                "imagen": "producto_ciabatta_pesto_tomate_queso.jpg",
            },
            # --- Otros ---
            {
                "nombre": "Masa de Pizza Pre Horneada",
                "descripcion": (
                    "Masa pre horneada con pulpa de tomate natural sin aditivos. Elaborada con "
                    "agua, harina de pizza, masa madre, sal y aceite de oliva extra virgen. "
                    "Vegana. Producto disponible a pedido. Peso neto aproximado: 450 g."
                ),
                "precio": 3900,
                "stock": 25,
                "categoria": otros,
                "imagen": "producto_masa_pizza_pre_horneada.jpg",
            },
        ]

        # Información de la etiqueta real de los panes de molde (alérgenos).
        alergenos = (
            " Contiene gluten (trigo); elaborado en líneas que también procesan leche, nueces y huevos."
        )
        # Corrige un error de tipeo del nombre en bases ya cargadas.
        Producto.objects.filter(nombre="Ciabatta Ajo Mozarella").update(nombre="Ciabatta Ajo Mozzarella")
        creados = 0
        actualizados = 0
        for datos in productos_demo:
            if datos["categoria"] in (integrales, blancos):
                datos["descripcion"] += alergenos
            producto = Producto.objects.filter(nombre=datos["nombre"]).first()
            ruta_imagen = settings.MEDIA_ROOT / "imagenes_productos" / datos["imagen"]

            if producto is None:
                producto = Producto(
                    nombre=datos["nombre"],
                    descripcion=datos["descripcion"],
                    precio=datos["precio"],
                    stock=datos["stock"],
                    categoria=datos["categoria"],
                )
                if ruta_imagen.exists():
                    # La foto ya está en media/: se enlaza por nombre, sin copiarla
                    # (copiarla generaba archivos duplicados con sufijos al azar).
                    producto.imagen.name = f"imagenes_productos/{datos['imagen']}"
                producto.save()
                creados += 1
            else:
                # Ya existía (por ejemplo, de una versión anterior del
                # catálogo): actualiza descripción/categoría con los datos
                # reales, sin tocar precio/stock que puedan haberse editado
                # a mano desde el panel admin.
                producto.descripcion = datos["descripcion"]
                producto.categoria = datos["categoria"]
                if ruta_imagen.exists():
                    producto.imagen.name = f"imagenes_productos/{datos['imagen']}"
                producto.save()
                actualizados += 1

        if not User.objects.filter(username="admin").exists():
            User.objects.create_superuser("admin", "admin@cestino.local", "cestino2025")
            self.stdout.write(self.style.SUCCESS("Usuario admin creado (admin / cestino2025)"))

        self.stdout.write(
            self.style.SUCCESS(f"Listo. {creados} productos nuevos creados, {actualizados} actualizados.")
        )
