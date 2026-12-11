# Cestino Masa Madre — Prototipo funcional

Sistema web de gestión de pedidos para la panadería Cestino Masa Madre.
Construido en **Django 5.2 LTS + PostgreSQL 16 + Bootstrap 5**, a partir del código
base y los requerimientos (HU01–HU07) de los informes de la Unidad 2.

## Qué hace

- **Catálogo** con filtro por categoría, buscador y aviso de stock bajo / sin stock (HU01)
- **Carrito de compras** con cantidades editables, persistente en la sesión (HU02)
- **Checkout** como invitado o con cuenta, que genera un pedido real y descuenta stock (HU03)
- **Registro e inicio de sesión** de clientes (HU04)
- **Historial "Mis pedidos"** para usuarios autenticados (HU05)
- **Panel de administración** (solo staff): alta/edición/baja de productos, alertas de stock bajo, gestión de pedidos y cambio de estado (HU06, HU07)

## Requisitos

- Python 3.10 o superior
- pip
- PostgreSQL 16 (instalado o vía Docker; ver paso 4)

## Inicio rápido con base de datos (iniciar.bat / iniciar.sh)

- Windows: doble clic en `iniciar.bat`. macOS / Linux: `./iniciar.sh`.

El script crea el entorno virtual, instala las dependencias (la primera vez, con internet) y
ejecuta `preparar_bd.py`, que:

1. busca un servidor PostgreSQL local (puertos 5432 a 5435),
2. crea el usuario y la base `cestino` si no existen (pide una vez la contraseña del usuario
   `postgres`), y
3. si no hay PostgreSQL, usa SQLite (`DJANGO_DB=sqlite`, archivo `db.sqlite3`) y lo avisa.

Después aplica las migraciones, carga los 12 productos y abre el sitio en http://127.0.0.1:8000/.
Panel de administración: usuario `admin`, clave `cestino2025`.

## Fotos de los productos

**Estado:** 11 de los 12 productos ya tienen foto real (panes de molde y las cuatro ciabattas). Falta solo la
Masa de Pizza Pre Horneada, que sigue con el cartel "Foto pendiente". Para ver las fotos nuevas en una base ya cargada: `python manage.py seed_datos`
(vuelve a enlazar las fotos y actualiza las descripciones, sin tocar precios ni stock).

Cada producto tiene un cartel "Foto pendiente" generado automáticamente
como imagen de relleno (en `media/imagenes_productos/`), con un nombre de
archivo propio por producto. Para poner las fotos reales:

1. Consigue la foto (foto propia, o de un banco de imágenes **gratuito y
   de uso libre** como [unsplash.com](https://unsplash.com/s/photos/sourdough-bread),
   [pexels.com](https://www.pexels.com/search/sourdough%20bread/) o
   [pixabay.com](https://pixabay.com/images/search/ciabatta/) — evita
   copiar fotos de otros sitios comerciales, casi siempre tienen derechos
   de autor).
2. Reemplaza el archivo correspondiente dentro de
   `media/imagenes_productos/` (mismo nombre — la lista completa está en
   `media/imagenes_productos/LEEME.txt` y también como comentario junto a
   cada producto en `productos/management/commands/seed_datos.py`).
3. Recarga el catálogo en el navegador — no hace falta tocar código ni
   volver a correr ningún comando.

También puedes subir cada foto desde el panel de administración
(`/panel/productos/` > Editar > elegir archivo > Guardar), sin tocar
archivos a mano.

## Cómo ejecutarlo

```bash
# 1. Entrar a la carpeta del proyecto
cd cestino_masa_madre

# 2. Crear un entorno virtual (recomendado)
python3 -m venv venv
source venv/bin/activate        # En Windows: venv\Scripts\activate

# 3. Instalar dependencias
pip install -r requirements.txt

# 4. Levantar PostgreSQL (con Docker; si ya tienes PostgreSQL instalado,
#    crea una base "cestino" con usuario "cestino" y la clave que prefieras)
docker compose up -d

# 5. Crear las tablas (la conexión se configura con variables de entorno;
#    por defecto: cestino / cestino / cestino en 127.0.0.1:5432, ver .env.example)
python manage.py migrate

# 6. Cargar categorías y productos de ejemplo + un usuario admin
python manage.py seed_datos

# 7. Levantar el servidor
python manage.py runserver
```

Abre **http://127.0.0.1:8000/** en el navegador.

- Panel de administración de staff: **http://127.0.0.1:8000/panel/**
  (usuario `admin`, contraseña `cestino2025` — creado por `seed_datos`)
- Admin genérico de Django (opcional, más técnico): **http://127.0.0.1:8000/admin/**

Si prefieres no usar `seed_datos`, puedes crear tu propio superusuario con:

```bash
python manage.py createsuperuser
```

## Estructura del proyecto

```
cestino_masa_madre/
├── manage.py
├── requirements.txt
├── cestino_masa_madre/       # configuración del proyecto (settings, urls)
└── productos/                 # app principal
    ├── models.py               # Categoria, Producto, Pedido, DetallePedido
    ├── views.py                # catálogo, carrito, checkout, panel admin
    ├── cart.py                 # carrito basado en sesión
    ├── forms.py                # registro, checkout, alta de productos
    ├── admin.py                 # registro en el admin de Django
    ├── management/commands/seed_datos.py
    └── templates/productos/
```

## Decisiones de stack

Django 5.2 LTS con **PostgreSQL 16** como base de datos de servidor
(usuario y contraseña propios, transacciones y respaldo en línea). La
conexión y los secretos se leen de variables de entorno
(`DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`,
`DB_CONN_MAX_AGE`, `DJANGO_SECRET_KEY`, `DJANGO_DEBUG`,
`DJANGO_ALLOWED_HOSTS`; ver `.env.example`). Con `DJANGO_DEBUG=0` se
activan HTTPS obligatorio, cookies seguras y HSTS.

- Desarrollo local: `docker compose up -d` levanta PostgreSQL con los
  valores por defecto.
- Con Gunicorn (producción) se recomienda `DB_CONN_MAX_AGE=60`; con el
  servidor de desarrollo de Django déjalo en 0.
- Respaldo: `pg_dump -Fc cestino -f respaldo.dump`; restauración:
  `pg_restore -d cestino --no-owner respaldo.dump`.

## Qué faltaba en el código original y qué se corrigió

- El checkout **no guardaba pedidos**: solo vaciaba el carrito. Ahora
  crea `Pedido` + `DetallePedido` reales y descuenta stock.
- El carrito solo guardaba IDs de producto, sin cantidad.
- No existían categorías ni control de stock.
- No había panel de administración más allá del admin genérico vacío.
- No había historial de pedidos por usuario.
- Las plantillas de login/registro tenían HTML duplicado (rompían el layout).

## Qué extendería primero

1. **Notificaciones por email reales** (con `django.core.mail` +
   backend SMTP o consola) para la confirmación de pedido — hoy está
   simulada en el mensaje de éxito.
2. **Tests automatizados** (`pytest-django` o `TestCase`) para el
   flujo de checkout y el descuento de stock, que es la parte más
   sensible a bugs (condiciones de carrera si dos personas compran el
   último producto al mismo tiempo).
3. **Paginación** en el catálogo y en el panel de pedidos, para cuando
   haya más productos/pedidos que quepan en una pantalla.
4. **Roles diferenciados** (ej. "vendedor" vs "administrador") si el
   negocio lo requiere, hoy todo `is_staff` tiene los mismos permisos.
5. **Pasarela de pago real** (Webpay/Flow en Chile, o Stripe) en vez
   del checkout simulado.

## App instalable (PWA) y aviso de pedidos nuevos

El sitio incluye una aplicación web progresiva (PWA): se puede instalar en el teléfono o en el computador
con ícono propio y pantalla completa, y el personal recibe un aviso de cada pedido nuevo.

- `manifest.webmanifest`, `sw.js` y `/sin-conexion/`: instalación, service worker y página sin conexión.
- `/panel/api/pedidos-nuevos/`: JSON solo para personal (staff); la app lo consulta cada 15 s.
- Los avisos funcionan mientras la app esté abierta (primer o segundo plano). Con la app cerrada haría falta
  Web Push con un servidor de notificaciones: queda como mejora futura.
- Una PWA exige HTTPS o `localhost`. En el computador funciona en `http://localhost:8000`. Para el teléfono hace falta
  una dirección HTTPS, por ejemplo un túnel: `cloudflared tunnel --url http://localhost:8000` y, antes de iniciar el
  servidor, definir `DJANGO_ALLOWED_HOSTS=.trycloudflare.com,127.0.0.1,localhost` y
  `DJANGO_CSRF_TRUSTED_ORIGINS=https://*.trycloudflare.com`.
- Pruebas: 8 pruebas nuevas (`PWAYAvisosTests`), en total 40.

## Pruebas automatizadas

El proyecto incluye 32 pruebas (`productos/tests.py`) asociadas a las historias de usuario HU01–HU07
y a los casos de prueba CP-01 a CP-32 del informe de la Unidad 2.

```
python manage.py test
```

Para medir cobertura (opcional): `pip install coverage`, luego
`coverage run --source=productos manage.py test` y `coverage report`.
