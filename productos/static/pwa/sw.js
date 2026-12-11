/* Service worker de Cestino Masa Madre (PWA).
 * - Guarda en caché solo la "cáscara" estática (íconos, estilos propios y la página sin conexión).
 * - Las páginas de la tienda y del panel siempre van a la red: los precios, el stock y los pedidos
 *   no se muestran desde la caché, para no entregar datos desactualizados.
 * - Si no hay conexión al navegar, muestra /sin-conexion/.
 */
const VERSION = 'cestino-v1';
const SHELL = ['/sin-conexion/', '/static/pwa/icon-192.png', '/static/pwa/icon-512.png', '/static/css/estilos.css'];

self.addEventListener('install', (event) => {
  event.waitUntil(caches.open(VERSION).then((c) => c.addAll(SHELL)).then(() => self.skipWaiting()));
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== VERSION).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', (event) => {
  const req = event.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;

  if (req.mode === 'navigate') {
    event.respondWith(fetch(req).catch(() => caches.match('/sin-conexion/')));
    return;
  }
  if (url.pathname.startsWith('/static/')) {
    event.respondWith(caches.match(req).then((hit) => hit || fetch(req)));
  }
});

self.addEventListener('notificationclick', (event) => {
  event.notification.close();
  const destino = (event.notification.data && event.notification.data.url) || '/panel/pedidos/';
  event.waitUntil(
    self.clients.matchAll({ type: 'window', includeUncontrolled: true }).then((wins) => {
      for (const w of wins) {
        if ('focus' in w) { w.navigate(destino); return w.focus(); }
      }
      return self.clients.openWindow(destino);
    })
  );
});
