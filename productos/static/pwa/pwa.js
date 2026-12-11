/* Registro del service worker y aviso de pedidos nuevos para el personal (staff).
 * El aviso consulta cada 15 s un endpoint JSON del panel. Funciona mientras la app
 * o la pestaña estén abiertas (en primer o segundo plano). Un aviso con la app
 * cerrada requeriría Web Push con un servidor de notificaciones: queda como mejora futura.
 */
(function () {
  'use strict';
  var script = document.currentScript;

  if ('serviceWorker' in navigator && (window.isSecureContext)) {
    navigator.serviceWorker.register('/sw.js', { scope: '/' }).catch(function () {});
  }

  var url = script && script.dataset.pollUrl;
  if (!url) return;                       // solo para usuarios staff
  var KEY = 'cestino_ultimo_pedido';
  var INTERVALO = 15000;
  var titulo = document.title;

  function leer() { try { return parseInt(localStorage.getItem(KEY), 10); } catch (e) { return NaN; } }
  function guardar(v) { try { localStorage.setItem(KEY, String(v)); } catch (e) {} }

  function banner(texto) {
    var cont = document.getElementById('aviso-pedidos');
    if (!cont) {
      cont = document.createElement('div');
      cont.id = 'aviso-pedidos';
      cont.className = 'alert alert-warning alert-dismissible fade show position-fixed top-0 start-50 translate-middle-x mt-3 shadow';
      cont.style.cssText = 'position:fixed;top:12px;left:50%;transform:translateX(-50%);z-index:2000;max-width:92vw;padding:12px 40px 12px 16px;border-radius:8px;background:#fff3cd;border:1px solid #ffe69c;box-shadow:0 4px 12px rgba(0,0,0,.2)';
      cont.setAttribute('role', 'alert');
      document.body.appendChild(cont);
    }
    cont.innerHTML = '';
    var a = document.createElement('a');
    a.href = '/panel/pedidos/'; a.className = 'alert-link'; a.textContent = texto;
    cont.appendChild(a);
    var b = document.createElement('button');
    b.type = 'button'; b.className = 'btn-close'; b.style.cssText = 'position:absolute;top:10px;right:10px'; b.setAttribute('aria-label', 'Cerrar');
    b.onclick = function () { cont.remove(); document.title = titulo; };
    cont.appendChild(b);
  }

  function notificar(nuevos) {
    var n = nuevos.length;
    var ult = nuevos[n - 1];
    var texto = n === 1
      ? 'Pedido nuevo #' + ult.id + ' de ' + ult.cliente + ' (' + ult.total + ')'
      : n + ' pedidos nuevos, el último #' + ult.id + ' de ' + ult.cliente;
    banner(texto);
    document.title = '(' + n + ') ' + titulo;
    if ('Notification' in window && Notification.permission === 'granted') {
      var opts = { body: texto, icon: '/static/pwa/icon-192.png', badge: '/static/pwa/icon-192.png',
                   tag: 'pedido-nuevo', data: { url: '/panel/pedidos/' }, vibrate: [200, 100, 200] };
      if (navigator.serviceWorker && navigator.serviceWorker.ready) {
        navigator.serviceWorker.ready.then(function (reg) { reg.showNotification('Cestino: pedido nuevo', opts); })
          .catch(function () { try { new Notification('Cestino: pedido nuevo', opts); } catch (e) {} });
      } else { try { new Notification('Cestino: pedido nuevo', opts); } catch (e) {} }
    }
    if (location.pathname === '/panel/pedidos/') { setTimeout(function () { location.reload(); }, 2500); }
  }

  function consultar() {
    var desde = leer();
    var q = isNaN(desde) ? '' : '?desde=' + desde;
    fetch(url + q, { credentials: 'same-origin', headers: { 'Accept': 'application/json' } })
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (d) {
        if (!d) return;
        if (!isNaN(desde) && d.nuevos && d.nuevos.length) notificar(d.nuevos);
        guardar(d.ultimo_id);
      })
      .catch(function () {});
  }

  /* Botón "Activar avisos" (el permiso exige un gesto del usuario). */
  function estadoBoton() {
    var btn = document.getElementById('btn-avisos'), est = document.getElementById('estado-avisos');
    if (!btn) return;
    if (!('Notification' in window)) { btn.classList.add('d-none'); if (est) est.textContent = 'Este navegador no admite notificaciones.'; return; }
    if (Notification.permission === 'granted') { btn.classList.add('d-none'); if (est) est.textContent = 'Avisos activados: se notificará cada pedido nuevo mientras la app esté abierta.'; }
    else if (Notification.permission === 'denied') { btn.classList.add('d-none'); if (est) est.textContent = 'Los avisos están bloqueados en este navegador. Se pueden permitir desde la configuración del sitio.'; }
    btn.onclick = function () { Notification.requestPermission().then(estadoBoton); };
  }

  document.addEventListener('DOMContentLoaded', estadoBoton);
  consultar();
  setInterval(consultar, INTERVALO);
})();
