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
  if ("serviceWorker" in navigator) {
    window.addEventListener("load", function () {
      navigator.serviceWorker.register("/sw.js").catch(function () {});
    });
  }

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
              delay: { pageViews: 1, timeDelay: 25 }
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

  function evento(n, d) { try { if (typeof window.gtag === "function") window.gtag("event", n, d || {}); } catch (e) {} }
  var instalada = (window.matchMedia && window.matchMedia("(display-mode: standalone)").matches) ||
    window.navigator.standalone === true;
  iniciarAvisos();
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
    env.innerHTML = '<button class="nam-app-acceso" type="button">📲 Instalá la app del portal en tu celular</button>';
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
