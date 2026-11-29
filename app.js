/* App instalable de Noticias Alcorta y Zona.
   - Registra el service worker (sw.js): carga más rápida y últimas notas sin señal.
   - Muestra una invitación discreta para instalar la app:
       Android / Chrome: botón "Instalar" (usa el aviso propio del navegador).
       iPhone / iPad en Safari: explica los dos pasos (Compartir → "Agregar a inicio").
       Dentro de Instagram / Facebook (que no permiten instalar): invita a abrir el portal en el
       navegador (en Android, con un botón que lo abre directo en Chrome).
     No aparece si ya está instalada o si el lector la cerró
     (vuelve a ofrecerse a los 14 días). Analytics recibe "app_instalar_*". */
(function () {
  if ("serviceWorker" in navigator) {
    window.addEventListener("load", function () {
      navigator.serviceWorker.register("/sw.js").catch(function () {});
    });
  }

  var instalada = window.matchMedia && window.matchMedia("(display-mode: standalone)").matches ||
    window.navigator.standalone === true;
  function evento(n, d) { try { if (typeof window.gtag === "function") window.gtag("event", n, d || {}); } catch (e) {} }
  if (instalada) { evento("app_abierta"); return; }

  var CLAVE = "nam-app-cerrada";
  function cerradaHace() {
    try { var t = parseInt(localStorage.getItem(CLAVE) || "0", 10); return Date.now() - t; } catch (e) { return 1e15; }
  }
  if (cerradaHace() < 14 * 864e5) return;

  var ua = navigator.userAgent || "";
  var esIOS = /iPhone|iPad|iPod/.test(ua) || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
  var enApp = /Instagram|FBAN|FBAV|FB_IAB|Line\/|wv\)/.test(ua);
  var safariIOS = esIOS && /Safari/.test(ua) && !/CriOS|FxiOS|EdgiOS|OPiOS/.test(ua) && !enApp;
  var esAndroid = /Android/.test(ua);

  var aviso = null;
  var promptGuardado = null;

  var css =
    "#nam-app{position:fixed;left:12px;right:80px;bottom:14px;z-index:9998;max-width:440px;" +
    "background:#131313;color:#fff;border-radius:16px;box-shadow:0 10px 30px rgba(0,0,0,.35);" +
    "padding:12px 12px 12px 14px;display:flex;align-items:center;gap:12px;" +
    "font-family:'Plus Jakarta Sans',system-ui,-apple-system,'Segoe UI',sans-serif;" +
    "transform:translateY(140%);transition:transform .45s cubic-bezier(.2,.9,.3,1.2)}" +
    "#nam-app.visible{transform:none}" +
    "#nam-app img{width:44px;height:44px;border-radius:11px;flex:none}" +
    "#nam-app .t{flex:1;min-width:0;font-size:.86rem;line-height:1.3}" +
    "#nam-app .t b{display:block;font-size:.92rem}" +
    "#nam-app .t span{color:#cfcfcf}" +
    "#nam-app .ins{flex:none;background:#c8102e;color:#fff;border:0;border-radius:999px;padding:.6rem 1rem;" +
    "font-weight:800;font-size:.85rem;cursor:pointer;font-family:inherit;text-decoration:none;white-space:nowrap}" +
    "#nam-app{flex-wrap:wrap}#nam-app a.ins{order:5;flex:1 1 100%;text-align:center;padding:.7rem 1rem}" +
    "#nam-app .x{flex:none;background:transparent;color:#aaa;border:0;font-size:1.3rem;line-height:1;cursor:pointer;padding:.2rem .3rem}" +
    "@media (min-width:700px){#nam-app{left:auto;right:84px}}";

  function crear(texto, conBoton) {
    if (aviso) return aviso;
    var st = document.createElement("style");
    st.textContent = css;
    document.head.appendChild(st);
    aviso = document.createElement("div");
    aviso.id = "nam-app";
    aviso.setAttribute("role", "dialog");
    aviso.setAttribute("aria-label", "Instalar la app de Noticias Alcorta y Zona");
    aviso.innerHTML =
      '<img src="/img/app/icono-192.png" alt="" />' +
      '<div class="t">' + texto + "</div>" +
      (conBoton === true ? '<button class="ins" type="button">Instalar</button>' : "") +
      (typeof conBoton === "string" ? '<a class="ins" href="' + conBoton + '">Abrir en Chrome</a>' : "") +
      '<button class="x" type="button" aria-label="Cerrar">×</button>';
    document.body.appendChild(aviso);
    aviso.querySelector(".x").addEventListener("click", function () {
      try { localStorage.setItem(CLAVE, String(Date.now())); } catch (e) {}
      cerrar();
      evento("app_instalar_cerrado");
    });
    var b = aviso.querySelector(".ins");
    if (b && b.tagName === "A") b.addEventListener("click", function () { evento("app_instalar_abrir_chrome"); });
    if (b && b.tagName === "BUTTON") b.addEventListener("click", function () {
      if (!promptGuardado) return;
      promptGuardado.prompt();
      evento("app_instalar_toque");
      promptGuardado.userChoice.then(function (r) {
        evento(r && r.outcome === "accepted" ? "app_instalar_aceptado" : "app_instalar_rechazado");
        promptGuardado = null;
        cerrar();
      });
    });
    requestAnimationFrame(function () { requestAnimationFrame(function () { aviso.classList.add("visible"); }); });
    evento("app_instalar_mostrado", { plataforma: enApp ? "instagram_facebook" : (conBoton ? "android" : "ios") });
    return aviso;
  }
  function cerrar() {
    if (!aviso) return;
    aviso.classList.remove("visible");
    var a = aviso;
    aviso = null;
    setTimeout(function () { if (a.parentNode) a.parentNode.removeChild(a); }, 500);
  }

  var DEMORA = 12000; /* no interrumpe apenas entra: espera unos segundos */

  window.addEventListener("beforeinstallprompt", function (e) {
    e.preventDefault();
    promptGuardado = e;
    setTimeout(function () {
      if (promptGuardado) crear("<b>Instalá la app</b><span>Noticias de Alcorta y la zona en tu inicio, con un toque.</span>", true);
    }, DEMORA);
  });
  window.addEventListener("appinstalled", function () { cerrar(); evento("app_instalada"); });

  /* Dentro de Instagram / Facebook no se puede instalar: se invita a abrir el portal en el navegador. */
  if (enApp) {
    setTimeout(function () {
      if (esAndroid) {
        var destino = location.host + location.pathname + (location.search ? location.search + "&" : "?") +
          "utm_source=instagram&utm_medium=abrir_app" + location.hash;
        var intent = "intent://" + destino + "#Intent;scheme=https;package=com.android.chrome;" +
          "S.browser_fallback_url=" + encodeURIComponent(location.href) + ";end";
        crear("<b>Tené el portal como app</b><span>Abrilo en Chrome y vas a poder instalarlo en tu inicio.</span>", intent);
      } else {
        crear("<b>Tené el portal como app</b><span>Tocá <b style=\"display:inline\">⋯</b> arriba a la derecha y elegí " +
          "<b style=\"display:inline\">«Abrir en el navegador»</b>. Ahí lo instalás con «Agregar a inicio».</span>", false);
      }
    }, 8000);
    return;
  }

  if (safariIOS) {
    setTimeout(function () {
      crear("<b>Instalá la app</b><span>Tocá <b style=\"display:inline\">Compartir</b> (el cuadrado con la flecha ↑) y después <b style=\"display:inline\">«Agregar a inicio»</b>.</span>", false);
    }, DEMORA);
  }
})();
