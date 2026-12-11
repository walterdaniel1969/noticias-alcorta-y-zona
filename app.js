/* App instalable de Noticias Alcorta y Zona.
   - Registra el service worker (sw.js): carga más rápida y últimas notas sin señal.
   - Invitación para instalar la app, según dónde se abre el portal:
       Android / Chrome: botón "Instalar" (aviso propio del navegador).
       iPhone / iPad en Safari: los dos pasos (Compartir → "Agregar a inicio").
       Dentro de Instagram / Facebook (no permiten instalar): invita a abrir el portal en el
       navegador (en Android, con un botón que lo abre directo en Chrome).
   - La tarjeta aparece sola a los pocos segundos; si el lector la cierra, no vuelve a aparecer
     sola por 14 días. Además hay un acceso fijo "📲 Instalá la app" debajo del botón de
     Instagram que la muestra siempre que se toque.
   - Prueba: agregando ?app=1 a la dirección, la tarjeta aparece aunque se haya cerrado.
   Analytics recibe "app_instalar_*". */
(function () {
  /* ---------- Diagnóstico: noticiasalcortayzona.com/?diag=1 muestra el estado de la app y los avisos ---------- */
  window.__namDiag = { prompt: false, errores: [] };
  window.addEventListener("beforeinstallprompt", function () { window.__namDiag.prompt = true; });
  window.addEventListener("error", function (e) { window.__namDiag.errores.push(String(e.message).slice(0, 120)); });
  if (/[?&]diag=1\b/.test(location.search)) {
    window.addEventListener("load", function () { setTimeout(mostrarDiagnostico, 6000); });
  }
  function mostrarDiagnostico() {
    var filas = [];
    function f(k, v) { filas.push("<tr><td style='padding:3px 8px;color:#aaa'>" + k + "</td><td style='padding:3px 8px'><b>" + v + "</b></td></tr>"); }
    var ua = navigator.userAgent || "";
    var m = ua.match(/(Chrome|CriOS|Firefox|Safari|SamsungBrowser|Instagram)\/?\s?[\d.]+/g) || [];
    f("Navegador", m.join(" ") || ua.slice(0, 60));
    f("Abierta como app", ((window.matchMedia && window.matchMedia("(display-mode: standalone)").matches) || navigator.standalone) ? "sí" : "no");
    f("Chrome ofreció instalar", window.__namDiag.prompt ? "sí" : "no");
    var cerr = 0; try { cerr = parseInt(localStorage.getItem("nam-app-cerrada") || "0", 10); } catch (e) {}
    f("Tarjeta cerrada", cerr ? new Date(cerr).toLocaleString("es-AR") : "nunca");
    f("Permiso de avisos", typeof Notification !== "undefined" ? Notification.permission : "no soportado");
    f("Avisos soportados", ("PushManager" in window) ? "sí" : "no");
    f("Errores", window.__namDiag.errores.length ? window.__namDiag.errores.join(" | ") : "ninguno");
    var cuerpo = document.createElement("div");
    cuerpo.style.cssText = "position:fixed;inset:10px;z-index:2147483647;background:#111;color:#fff;border-radius:14px;padding:14px;overflow:auto;font:13px/1.35 system-ui,sans-serif;box-shadow:0 10px 40px rgba(0,0,0,.6)";
    function pintar(extra) {
      cuerpo.innerHTML = "<div style='font-size:16px;font-weight:800;margin-bottom:8px'>Diagnóstico · sacale una captura</div>" +
        "<table style='border-collapse:collapse'>" + filas.join("") + (extra || "") + "</table>" +
        "<button id='nam-diag-reset' style='margin-top:12px;background:#c8102e;color:#fff;border:0;border-radius:999px;padding:10px 16px;font-weight:800'>Reiniciar app y avisos</button> " +
        "<button id='nam-diag-cerrar' style='margin-top:12px;background:#444;color:#fff;border:0;border-radius:999px;padding:10px 16px'>Cerrar</button>";
      cuerpo.querySelector("#nam-diag-cerrar").onclick = function () { cuerpo.remove(); };
      cuerpo.querySelector("#nam-diag-reset").onclick = function () {
        try { localStorage.removeItem("nam-app-cerrada"); } catch (e) {}
        var fin = function () { location.href = "/?app=1"; };
        if (navigator.serviceWorker && navigator.serviceWorker.getRegistrations) {
          navigator.serviceWorker.getRegistrations().then(function (rs) {
            return Promise.all(rs.map(function (r) { return r.unregister(); }));
          }).then(fin, fin);
        } else fin();
      };
    }
    pintar("<tr><td colspan=2 style='padding:3px 8px;color:#aaa'>cargando datos…</td></tr>");
    document.body.appendChild(cuerpo);
    var extra = "";
    function fila(k, v) { extra += "<tr><td style='padding:3px 8px;color:#aaa'>" + k + "</td><td style='padding:3px 8px'><b>" + v + "</b></td></tr>"; }
    var swP = (navigator.serviceWorker && navigator.serviceWorker.getRegistrations) ? navigator.serviceWorker.getRegistrations() : Promise.resolve([]);
    swP.then(function (rs) {
      fila("Service worker", rs.length ? rs.map(function (r) { var w = r.active || r.waiting || r.installing; return w ? w.scriptURL.replace(location.origin, "") : "?"; }).join(" · ") : "ninguno");
    }).catch(function (e) { fila("Service worker", "error " + e.message); }).then(function () {
      var listo = false;
      var t = setTimeout(function () { if (!listo) { fila("OneSignal", "no cargó"); pintar(extra); } }, 5000);
      (window.OneSignalDeferred = window.OneSignalDeferred || []).push(function (OS) {
        listo = true; clearTimeout(t);
        try {
          fila("OneSignal permiso", String(OS.Notifications.permission));
          fila("OneSignal suscripto", String(OS.User.PushSubscription.optedIn));
          fila("OneSignal ID", OS.User.PushSubscription.id || "(sin ID)");
          fila("OneSignal token", OS.User.PushSubscription.token ? "sí" : "no");
        } catch (e) { fila("OneSignal", "error " + e.message); }
        pintar(extra);
      });
    });
  }

  if ("serviceWorker" in navigator) {
    window.addEventListener("load", function () {
      /* Si ya hay un service worker (por ejemplo el que registró OneSignal, que es este mismo sw.js
         con sus datos en la dirección), no se lo reemplaza: si no, OneSignal pierde la suscripción. */
      navigator.serviceWorker.getRegistration("/").then(function (r) {
        if (!r) navigator.serviceWorker.register("/sw.js").catch(function () {});
        else r.update().catch(function () {}); // busca si hay versión nueva del portal
      }).catch(function () {});
    });
  }

  /* ---------- Pestaña o app abierta hace rato: se actualiza sola ----------
     Si la portada quedó abierta de fondo más de 20 minutos (pestaña olvidada en la PC o la app
     en el celular), al volver se recarga para mostrar las noticias y anuncios del momento.
     No recarga si hay una nota abierta, para no cortar la lectura. */
  (function () {
    var LIMITE = 20 * 60 * 1000;
    var oculta = null;
    function enPortada() {
      return (location.pathname === "/" || location.pathname === "/index.html") && !/^#nota-/.test(location.hash);
    }
    document.addEventListener("visibilitychange", function () {
      if (document.hidden) { oculta = Date.now(); return; }
      if (oculta && Date.now() - oculta > LIMITE && enPortada() && navigator.onLine !== false) location.reload();
      oculta = null;
    });
  })();

  /* ---------- Avisos de "Último momento" (OneSignal Web Push) ----------
     Usa el mismo service worker del portal (sw.js importa el de OneSignal).
     La invitación ("¿Querés recibir...?") aparece a los 25 s de la primera visita,
     no dentro de Instagram/Facebook (ahí el celular no permite avisos). */
  var ONESIGNAL_APP_ID = "22e7a8d1-2b3c-4780-9ee2-735407ceb41c";
  function iniciarAvisos() {
    var uaA = navigator.userAgent || "";
    if (/Instagram|FBAN|FBAV|FB_IAB|FBIOS|Line\/|; wv\)/.test(uaA)) return;
    if (!("serviceWorker" in navigator) || !("PushManager" in window) || !("Notification" in window)) return;
    window.OneSignalDeferred = window.OneSignalDeferred || [];
    window.OneSignalDeferred.push(function (OneSignal) {
      return OneSignal.init({
        appId: ONESIGNAL_APP_ID,
        serviceWorkerPath: "sw.js",
        serviceWorkerParam: { scope: "/" },
        notifyButton: { enable: false },
        welcomeNotification: { title: "Noticias Alcorta y Zona", message: "¡Listo! Te avisamos cuando haya noticias de último momento." },
        promptOptions: {
          slidedown: {
            prompts: [{
              type: "push",
              autoPrompt: true,
              text: {
                actionMessage: "¿Querés que te avisemos al instante las noticias de último momento de Alcorta y la zona?",
                acceptButton: "Sí, avisame",
                cancelButton: "Ahora no"
              },
              delay: { pageViews: 1, timeDelay: 15 }
            }]
          }
        }
      }).then(function () {
        try {
          OneSignal.Notifications.addEventListener("permissionChange", function (ok) {
            evento(ok ? "avisos_aceptados" : "avisos_rechazados");
          });
        } catch (e) {}
      });
    });
    var sc = document.createElement("script");
    sc.src = "https://cdn.onesignal.com/sdks/web/v16/OneSignalSDK.page.js";
    sc.defer = true;
    document.head.appendChild(sc);
  }

  /* Botón fijo "🔔 Activar avisos" (también dentro de la app instalada). */
  function mensajeAvisos(html) {
    var viejo = document.getElementById("nam-avisos-msj");
    if (viejo) viejo.parentNode.removeChild(viejo);
    var m = document.createElement("div");
    m.id = "nam-avisos-msj";
    m.setAttribute("role", "status");
    m.style.cssText = "position:fixed;left:12px;right:80px;max-width:440px;bottom:calc(14px + env(safe-area-inset-bottom,0px));" +
      "z-index:2147483001;background:#131313;color:#fff;border-radius:16px;box-shadow:0 10px 30px rgba(0,0,0,.35);" +
      "padding:14px 40px 14px 16px;font:500 .9rem/1.35 'Plus Jakarta Sans',system-ui,sans-serif";
    m.innerHTML = html + '<button type="button" aria-label="Cerrar" style="position:absolute;top:8px;right:8px;background:none;border:0;color:#aaa;font-size:1.3rem;cursor:pointer">×</button>';
    m.querySelector("button").onclick = function () { m.parentNode && m.parentNode.removeChild(m); };
    document.body.appendChild(m);
    setTimeout(function () { if (m.parentNode) m.parentNode.removeChild(m); }, 15000);
  }
  function activarAvisos() {
    var uaB = navigator.userAgent || "";
    var enAppB = /Instagram|FBAN|FBAV|FB_IAB|FBIOS|Line\/|; wv\)/.test(uaB);
    var iosB = /iPhone|iPad|iPod/.test(uaB) || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
    var standB = (window.matchMedia && window.matchMedia("(display-mode: standalone)").matches) || navigator.standalone === true;
    evento("avisos_boton");
    if (enAppB) {
      mensajeAvisos("<b>Los avisos no funcionan dentro de Instagram.</b><br>Tocá <b>⋯</b> arriba a la derecha → <b>«Abrir en el navegador»</b> y activalos desde ahí.");
      return;
    }
    if (iosB && !standB) {
      mensajeAvisos("<b>En iPhone, los avisos funcionan desde la app.</b><br>Primero instalala: <b>Compartir</b> (↑) → <b>«Agregar a inicio»</b>. Después abrí la app desde el ícono y tocá de nuevo «Activar avisos».");
      return;
    }
    if (!("PushManager" in window) || !("Notification" in window)) {
      mensajeAvisos("<b>Este navegador no permite avisos.</b><br>Probá desde Chrome en Android, o desde la app instalada en iPhone.");
      return;
    }
    if (Notification.permission === "denied") {
      mensajeAvisos("<b>Los avisos están bloqueados para este sitio.</b><br>Tocá el candado 🔒 al lado de la dirección → <b>Permisos</b> → <b>Notificaciones: Permitir</b>.");
      return;
    }
    var respondio = false;
    setTimeout(function () {
      if (!respondio) mensajeAvisos("<b>No se pudo conectar con el servicio de avisos.</b><br>Revisá la conexión y probá de nuevo en un rato.");
    }, 8000);
    window.OneSignalDeferred = window.OneSignalDeferred || [];
    window.OneSignalDeferred.push(function (OneSignal) {
      respondio = true;
      try {
        if (OneSignal.Notifications.permission && OneSignal.User.PushSubscription.optedIn) {
          mensajeAvisos("<b>✓ Ya tenés los avisos activados.</b><br>Te vamos a avisar las noticias de último momento de Alcorta.");
          return;
        }
        var pedir = OneSignal.Notifications.permission ? OneSignal.User.PushSubscription.optIn()
          : OneSignal.Notifications.requestPermission();
        Promise.resolve(pedir).catch(function () {}).then(function () {
          setTimeout(function () {
            var p = (typeof Notification !== "undefined") ? Notification.permission : "default";
            if (OneSignal.Notifications.permission || p === "granted") {
              try { OneSignal.User.PushSubscription.optIn(); } catch (e) {}
              mensajeAvisos("<b>✓ ¡Listo! Avisos activados.</b><br>Te vamos a avisar las noticias de último momento de Alcorta.");
              evento("avisos_aceptados", { origen: "boton" });
            } else if (p === "denied") {
              mensajeAvisos("<b>Chrome tiene bloqueados los avisos de este sitio.</b><br>Tocá el ícono a la izquierda de la dirección (🔒 o ⚙) → <b>Permisos</b> → <b>Notificaciones</b> → <b>Permitir</b>. Después tocá de nuevo «Activar avisos».");
              evento("avisos_bloqueados");
            } else {
              mensajeAvisos("<b>Chrome no mostró la pregunta.</b><br>Fijate si apareció una campanita 🔔 tachada en la barra de la dirección o abajo, y tocala para <b>Permitir</b>. Si no, tocá el ícono a la izquierda de la dirección → <b>Permisos</b> → <b>Notificaciones</b> → <b>Permitir</b>.");
              evento("avisos_sin_pregunta");
            }
          }, 1500);
        });
      } catch (e) {
        mensajeAvisos("No se pudieron activar los avisos. Probá de nuevo en un rato.");
      }
    });
  }
  function ponerBotonAvisos() {
    var ig = document.querySelector(".btn-instagram");
    if (!ig || document.querySelector(".nam-avisos-acceso")) return;
    var b = document.createElement("div");
    b.className = "nam-avisos-envoltura";
    b.style.cssText = "text-align:center;flex:1 1 100%;width:100%";
    b.innerHTML = '<button class="nam-avisos-acceso" type="button" style="display:inline-block;margin:.45rem auto 0;' +
      'background:#c8102e;color:#fff;border:0;border-radius:999px;padding:.5rem 1.1rem;cursor:pointer;' +
      'font:800 .82rem \'Plus Jakarta Sans\',system-ui,sans-serif">🔔 Activar avisos<span class="nam-largo"> de último momento</span></button>';
    var despues = ig.parentNode.querySelector(".nam-app-acceso-envoltura") || ig;
    ig.parentNode.insertBefore(b, despues.nextSibling);
    if (getComputedStyle(ig.parentNode).display.indexOf("flex") !== -1) {
      ig.parentNode.style.flexWrap = "wrap";
      ig.parentNode.style.justifyContent = "center";
    }
    b.querySelector("button").addEventListener("click", activarAvisos);
  }

  /* ---------- Invitación a volver, al final de cada nota (/notas/...) ----------
     La mayoría llega desde Facebook, lee una nota y se va. Al terminar el texto se le ofrece:
     dentro de Facebook → seguir la página; dentro de Instagram → seguir la cuenta;
     en el navegador o la app → activar los avisos de último momento.
     Analytics recibe "invitacion_final" (accion: facebook / instagram / avisos). */
  function ponerInvitacionFinal() {
    if (!/\/notas\//.test(location.pathname) || document.getElementById("nam-invitacion")) return;
    var texto = document.querySelector(".texto-nota");
    if (!texto) return;
    var uaC = navigator.userAgent || "";
    var enFacebook = /FBAN|FBAV|FB_IAB|FBIOS/.test(uaC);
    var enInstagram = /Instagram/.test(uaC);
    var titulo, boton, accion, enlace = null;
    if (enFacebook) {
      titulo = "¿Te gustó la nota? Seguinos en Facebook y enterate primero de lo que pasa en Alcorta y la zona.";
      boton = "👍 Seguir a Noticias Alcorta y Zona"; accion = "facebook";
      enlace = "https://www.facebook.com/61577795571598";
    } else if (enInstagram) {
      titulo = "¿Te gustó la nota? Seguinos en Instagram para no perderte nada de Alcorta y la zona.";
      boton = "📸 Seguir @noticias.alcorta"; accion = "instagram";
      enlace = "https://www.instagram.com/noticias.alcorta/";
    } else {
      try {
        if (typeof Notification !== "undefined" && Notification.permission === "granted") return;
      } catch (e) {}
      titulo = "¿Querés enterarte antes que nadie de lo que pasa en Alcorta y la zona?";
      boton = "🔔 Activar avisos de último momento"; accion = "avisos";
    }
    var caja = document.createElement("aside");
    caja.id = "nam-invitacion";
    caja.style.cssText = "margin:1.6rem 0 2rem;padding:1.1rem 1.2rem;border-radius:16px;background:#fff4f5;" +
      "border:1.5px solid #f3c6cd;text-align:center;font-family:'Plus Jakarta Sans',system-ui,sans-serif";
    var p = document.createElement("p");
    p.textContent = titulo;
    p.style.cssText = "margin:0 0 .8rem;font-weight:700;font-size:1rem;line-height:1.4;color:#26262a";
    var b = document.createElement(enlace ? "a" : "button");
    b.textContent = boton;
    if (enlace) { b.href = enlace; b.target = "_blank"; b.rel = "noopener"; } else { b.type = "button"; }
    b.style.cssText = "display:inline-block;background:#c8102e;color:#fff;border:0;border-radius:999px;" +
      "padding:.7rem 1.3rem;font:800 .9rem 'Plus Jakarta Sans',system-ui,sans-serif;text-decoration:none;cursor:pointer";
    b.addEventListener("click", function () {
      evento("invitacion_final", { accion: accion });
      if (!enlace) activarAvisos();
    });
    caja.appendChild(p); caja.appendChild(b);
    if (document.documentElement.classList.contains("oscuro")) {
      caja.style.background = "#2a1d20"; caja.style.borderColor = "#5a2a33"; p.style.color = "#f2f2f2";
    }
    texto.parentNode.insertBefore(caja, texto.nextSibling);
  }

  /* Enlace "Publicitá tu emprendimiento" en el pie de todas las páginas → /tu-comercio */
  function ponerEnlaceComercio() {
    var c = document.querySelector("footer .contactos");
    if (!c || c.querySelector(".nam-tu-comercio") || /\/tu-comercio/.test(location.pathname)) return;
    var a = document.createElement("a");
    a.className = "contacto nam-tu-comercio";
    a.href = "/tu-comercio?utm_source=portal&utm_medium=pie";
    a.textContent = "📣 Publicitá tu emprendimiento";
    a.style.fontWeight = "800";
    c.insertBefore(a, c.firstChild);
    var r = document.createElement("a");
    r.className = "contacto nam-resena";
    r.href = "https://g.page/r/CazBhbRgYxX7EBM/review";
    r.target = "_blank"; r.rel = "noopener";
    r.textContent = "⭐ Dejanos tu reseña en Google";
    r.addEventListener("click", function () { evento("clic_resena_google", { ubicacion: "pie" }); });
    c.insertBefore(r, a.nextSibling);
  }

  function evento(n, d) { try { if (typeof window.gtag === "function") window.gtag("event", n, d || {}); } catch (e) {} }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", ponerInvitacionFinal);
  else ponerInvitacionFinal();
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", ponerEnlaceComercio);
  else ponerEnlaceComercio();
  var instalada = (window.matchMedia && window.matchMedia("(display-mode: standalone)").matches) ||
    window.navigator.standalone === true;
  iniciarAvisos();
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", ponerBotonAvisos);
  else ponerBotonAvisos();
  if (instalada) { evento("app_abierta"); return; }

  var ua = navigator.userAgent || "";
  var esIOS = /iPhone|iPad|iPod/.test(ua) || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
  var esAndroid = /Android/.test(ua);
  var enApp = /Instagram|FBAN|FBAV|FB_IAB|FBIOS|Line\/|; wv\)/.test(ua);
  var safariIOS = esIOS && /Safari/.test(ua) && !/CriOS|FxiOS|EdgiOS|OPiOS/.test(ua) && !enApp;
  var forzar = /[?&]app=1\b/.test(location.search);

  var CLAVE = "nam-app-cerrada";
  function cerradaHace() {
    try { return Date.now() - parseInt(localStorage.getItem(CLAVE) || "0", 10); } catch (e) { return 1e15; }
  }

  var aviso = null;
  var promptGuardado = null;
  var cssPuesto = false;
  var css =
    "#nam-app{position:fixed;left:12px;right:80px;bottom:calc(14px + env(safe-area-inset-bottom,0px));z-index:2147483000;max-width:440px;" +
    "background:#131313;color:#fff;border-radius:16px;box-shadow:0 10px 30px rgba(0,0,0,.35);" +
    "padding:12px 12px 12px 14px;display:flex;flex-wrap:wrap;align-items:center;gap:12px;" +
    "font-family:'Plus Jakarta Sans',system-ui,-apple-system,'Segoe UI',sans-serif;" +
    "transform:translateY(160%);transition:transform .45s cubic-bezier(.2,.9,.3,1.2)}" +
    "#nam-app.visible{transform:none}" +
    "#nam-app img{width:44px;height:44px;border-radius:11px;flex:none}" +
    "#nam-app .t{flex:1;min-width:0;font-size:.86rem;line-height:1.3}" +
    "#nam-app .t b{display:block;font-size:.92rem}" +
    "#nam-app .t span{color:#cfcfcf}#nam-app .t span b{display:inline;font-size:inherit;color:#fff}" +
    "#nam-app .ins{flex:none;background:#c8102e;color:#fff;border:0;border-radius:999px;padding:.6rem 1rem;" +
    "font-weight:800;font-size:.85rem;cursor:pointer;font-family:inherit;text-decoration:none;white-space:nowrap}" +
    "#nam-app a.ins{order:5;flex:1 1 100%;text-align:center;padding:.7rem 1rem}" +
    "#nam-app .x{flex:none;background:transparent;color:#aaa;border:0;font-size:1.3rem;line-height:1;cursor:pointer;padding:.2rem .3rem}" +
    "@media (min-width:700px){#nam-app{left:auto;right:84px}}" +
    ".nam-app-acceso{display:inline-block;margin:.55rem auto 0;background:none;border:0;color:inherit;opacity:.85;" +
    "font:700 .82rem 'Plus Jakarta Sans',system-ui,sans-serif;text-decoration:underline;text-underline-offset:3px;cursor:pointer}" +
    ".nam-app-acceso-envoltura{text-align:center;flex:1 1 100%;width:100%}";
  function ponerCss() {
    if (cssPuesto) return;
    var st = document.createElement("style");
    st.textContent = css;
    document.head.appendChild(st);
    cssPuesto = true;
  }

  /* Qué decir según el lugar: [texto, botón] (botón: true = Instalar, "url" = Abrir en Chrome, false = sin botón) */
  function contenido() {
    if (enApp && esAndroid) {
      var destino = location.host + location.pathname + (location.search ? location.search + "&" : "?") +
        "utm_source=instagram&utm_medium=abrir_app" + location.hash;
      var intent = "intent://" + destino + "#Intent;scheme=https;package=com.android.chrome;" +
        "S.browser_fallback_url=" + encodeURIComponent(location.href) + ";end";
      return ["<b>Tené el portal como app</b><span>Abrilo en Chrome y vas a poder instalarlo en tu inicio.</span>", intent];
    }
    if (enApp) {
      return ["<b>Tené el portal como app</b><span>Tocá <b>⋯</b> arriba a la derecha y elegí <b>«Abrir en el navegador»</b> " +
        "(o «Abrir en Safari»). Ahí lo instalás con Compartir → <b>«Agregar a inicio»</b>.</span>", false];
    }
    if (promptGuardado) {
      return ["<b>Instalá la app</b><span>Noticias de Alcorta y la zona en tu inicio, con un toque.</span>", true];
    }
    if (esIOS) {
      return ["<b>Instalá la app</b><span>Tocá <b>Compartir</b> (el cuadrado con la flecha ↑) y después <b>«Agregar a inicio»</b>.</span>", false];
    }
    return ["<b>Instalá la app</b><span>Abrí el menú del navegador (⋮) y elegí <b>«Instalar app»</b> o <b>«Agregar a la pantalla principal»</b>.</span>", false];
  }

  function mostrar(origen) {
    if (aviso) return;
    ponerCss();
    var c = contenido();
    var boton = c[1];
    aviso = document.createElement("div");
    aviso.id = "nam-app";
    aviso.setAttribute("role", "dialog");
    aviso.setAttribute("aria-label", "Instalar la app de Noticias Alcorta y Zona");
    aviso.innerHTML =
      '<img src="/img/app/icono-192.png" alt="" />' +
      '<div class="t">' + c[0] + "</div>" +
      (boton === true ? '<button class="ins" type="button">Instalar</button>' : "") +
      (typeof boton === "string" ? '<a class="ins" href="' + boton + '">Abrir en Chrome</a>' : "") +
      '<button class="x" type="button" aria-label="Cerrar">×</button>';
    document.body.appendChild(aviso);
    aviso.querySelector(".x").addEventListener("click", function () {
      try { localStorage.setItem(CLAVE, String(Date.now())); } catch (e) {}
      cerrar();
      evento("app_instalar_cerrado");
    });
    var b = aviso.querySelector(".ins");
    if (b && b.tagName === "A") b.addEventListener("click", function () { evento("app_instalar_abrir_chrome"); });
    if (b && b.tagName === "BUTTON") b.addEventListener("click", instalarDirecto);
    setTimeout(function () { if (aviso) aviso.classList.add("visible"); }, 30);
    evento("app_instalar_mostrado", { plataforma: enApp ? "instagram_facebook" : (esIOS ? "ios" : "android"), origen: origen });
  }
  function cerrar() {
    if (!aviso) return;
    aviso.classList.remove("visible");
    var a = aviso;
    aviso = null;
    setTimeout(function () { if (a.parentNode) a.parentNode.removeChild(a); }, 500);
  }
  function instalarDirecto() {
    if (!promptGuardado) return;
    promptGuardado.prompt();
    evento("app_instalar_toque");
    promptGuardado.userChoice.then(function (r) {
      evento(r && r.outcome === "accepted" ? "app_instalar_aceptado" : "app_instalar_rechazado");
      promptGuardado = null;
      cerrar();
    });
  }

  /* Acceso fijo debajo del botón "Seguinos en Instagram" */
  function ponerAcceso() {
    var ig = document.querySelector(".btn-instagram");
    if (!ig || document.querySelector(".nam-app-acceso")) return;
    ponerCss();
    var env = document.createElement("div");
    env.className = "nam-app-acceso-envoltura";
    env.innerHTML = '<button class="nam-app-acceso" type="button">📲 Instalá la app<span class="nam-largo"> del portal en tu celular</span></button>';
    ig.parentNode.insertBefore(env, ig.nextSibling);
    if (getComputedStyle(ig.parentNode).display.indexOf("flex") !== -1) {
      ig.parentNode.style.flexWrap = "wrap";
      ig.parentNode.style.justifyContent = "center";
    }
    env.querySelector("button").addEventListener("click", function () {
      evento("app_instalar_acceso");
      if (promptGuardado && !enApp) { instalarDirecto(); return; }
      cerrar();
      setTimeout(function () { mostrar("acceso"); }, aviso ? 550 : 0);
    });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", ponerAcceso);
  else ponerAcceso();

  window.addEventListener("beforeinstallprompt", function (e) {
    e.preventDefault();
    promptGuardado = e;
  });
  window.addEventListener("appinstalled", function () {
    cerrar();
    var acc = document.querySelector(".nam-app-acceso-envoltura");
    if (acc) acc.parentNode.removeChild(acc);
    evento("app_instalada");
  });

  /* Aparición sola: 4 s dentro de Instagram/Facebook, 10 s en el navegador */
  if (forzar || cerradaHace() >= 14 * 864e5) {
    setTimeout(function () {
      if (enApp || esIOS || promptGuardado || forzar) mostrar("auto");
    }, forzar ? 1500 : (enApp ? 4000 : 10000));
  }
})();
