/* Service worker de Noticias Alcorta y Zona (app instalable).
   - Páginas (portada y notas): primero internet, así siempre se ven las noticias nuevas;
     si no hay señal, se muestra la última copia guardada.
   - Scripts y estilos: primero internet (los cambios llegan enseguida); sin señal, la copia.
   - Fotos e íconos: se muestran de la copia guardada y se renuevan de fondo.
   - No guarda audios ni videos (son pesados) ni nada de Google Analytics.
   Para forzar que todos los celulares tomen una versión nueva de este archivo, subí VERSION. */
/* Avisos de "Último momento" (OneSignal): se integran en este mismo service worker. */
try { importScripts("https://cdn.onesignal.com/sdks/web/v16/OneSignalSDK.sw.js"); } catch (e) {}

const VERSION = "v6";
const PAGINAS = "nam-paginas-" + VERSION;
const ARCHIVOS = "nam-archivos-" + VERSION;
const MAX_ARCHIVOS = 120;
const MAX_PAGINAS = 40;

self.addEventListener("install", (e) => {
  e.waitUntil(
    caches.open(PAGINAS).then((c) => c.addAll(["/"])).catch(() => {}).then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", (e) => {
  e.waitUntil(
    caches.keys()
      .then((claves) => Promise.all(claves.filter((k) => k.startsWith("nam-") && k !== PAGINAS && k !== ARCHIVOS)
        .map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

async function recortar(nombre, max) {
  const c = await caches.open(nombre);
  const claves = await c.keys();
  for (let i = 0; i < claves.length - max; i++) await c.delete(claves[i]);
}

self.addEventListener("fetch", (e) => {
  const req = e.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  if (url.origin !== location.origin) return;                 // Analytics, fotos externas, etc.
  if (/\.(mp3|mp4|m4a|webm|wav)$/i.test(url.pathname)) return; // audio y video: siempre de internet
  if (req.headers.has("range")) return;

  if (req.mode === "navigate") {
    e.respondWith((async () => {
      try {
        const r = await fetch(req);
        if (r.ok) {
          const c = await caches.open(PAGINAS);
          c.put(url.pathname === "/" ? "/" : req, r.clone()).then(() => recortar(PAGINAS, MAX_PAGINAS));
        }
        return r;
      } catch (err) {
        const c = await caches.open(PAGINAS);
        return (await c.match(req, { ignoreSearch: true })) || (await c.match("/")) ||
          new Response("<h1>Sin conexión</h1><p>Volvé a intentar cuando tengas señal.</p>",
            { headers: { "Content-Type": "text/html; charset=utf-8" } });
      }
    })());
    return;
  }

  /* Scripts y estilos: primero internet (así los cambios llegan enseguida); sin señal, la copia. */
  if (/\.(css|js|webmanifest)$/i.test(url.pathname)) {
    e.respondWith((async () => {
      const c = await caches.open(ARCHIVOS);
      try {
        const r = await fetch(req, { cache: "no-cache" }); // siempre confirma con el servidor
        if (r.ok) c.put(req, r.clone());
        return r;
      } catch (err) {
        return (await c.match(req)) || Response.error();
      }
    })());
    return;
  }

  if (/\.(jpg|jpeg|png|webp|gif|svg|woff2?)$/i.test(url.pathname)) {
    e.respondWith((async () => {
      const c = await caches.open(ARCHIVOS);
      const guardada = await c.match(req);
      const red = fetch(req).then((r) => {
        if (r.ok) c.put(req, r.clone()).then(() => recortar(ARCHIVOS, MAX_ARCHIVOS));
        return r;
      }).catch(() => guardada);
      return guardada || red;
    })());
  }
});
