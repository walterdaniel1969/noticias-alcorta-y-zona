/* portal.js — extras de lectura de Noticias Alcorta y Zona (lo cargan todas las páginas).

   - El tiempo en Alcorta (portada, arriba de la farmacia de turno). Datos de Open-Meteo, sin clave.
   - "Hace 2 h": a las notas publicadas hace menos de un día se les muestra cuánto hace (lee /horas.json).
   - Buscador: la página /buscar busca en todas las notas (lee /buscar.json).
   - Lo más leído: las 5 notas más vistas (lee /mas-leidas.json, que arma GitHub Actions con
     Google Analytics). Si el archivo no existe o tiene menos de 3 notas, el bloque no aparece.
   - Bloque "Sumate" al final de las notas y de la portada: mandanos tu noticia por WhatsApp,
     canal de WhatsApp (si está cargado abajo) y "Agregar a favoritos" de Google.

   Para activar el botón del canal de WhatsApp: pegá el link del canal en CANAL_WHATSAPP. */
(function () {
  var CANAL_WHATSAPP = "https://whatsapp.com/channel/0029Vb9hbkbAO7RJG1RSPc3r";            // ej.: "https://whatsapp.com/channel/0029Va..."; vacío = no se muestra
  var WHATSAPP = "5493465533243";     // número que recibe las noticias de los vecinos
  var SITIO = "noticiasalcortayzona.com";
  var TIKTOK = "https://www.tiktok.com/@noticias.alcorta";
  var LAT = -33.534, LON = -61.124;   // Alcorta, Santa Fe

  function $(s, r) { return (r || document).querySelector(s); }
  function $$(s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); }
  function esc(t) { return String(t == null ? "" : t).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }
  function leerGuardado(k) { try { return JSON.parse(localStorage.getItem(k) || "null"); } catch (e) { return null; } }
  function guardar(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} }
  function traer(url) {
    return fetch(url, { cache: "no-cache" }).then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); });
  }
  function evento(n, d) { try { if (typeof window.gtag === "function") window.gtag("event", n, d || {}); } catch (e) {} }
  var esPortada = !!document.getElementById("hero-slot");
  var idNota = (location.pathname.match(/^\/notas\/([^\/?#.]+)/) || [])[1] || "";

  var css =
    /* El tiempo */
    ".banda-clima{background:#e9f1fa;border-bottom:1px solid #e4e1da;margin-top:2.2rem;padding:1.3rem 0}" +
    ".banda-clima+.banda-farmacia{margin-top:0}" +
    ".clima{background:#fff;border:1px solid #e4e1da;border-left:5px solid #1d5fa8;border-radius:6px;padding:1rem 1.2rem;display:flex;flex-wrap:wrap;align-items:center;gap:.8rem 1.6rem}" +
    ".clima-etiqueta{display:flex;align-items:center;gap:.5rem;font-weight:800;color:#1d5fa8;font-size:.78rem;letter-spacing:.1em;text-transform:uppercase}" +
    ".clima-icono{display:inline-flex;align-items:center;justify-content:center;width:1.7rem;height:1.7rem;border-radius:50%;background:#1d5fa8;color:#fff;font-size:.95rem}" +
    ".clima-ahora{display:flex;align-items:center;gap:.7rem}" +
    ".clima-emoji{font-size:2.3rem;line-height:1}" +
    ".clima-temp{font-size:2.2rem;font-weight:900;color:#20242a;line-height:1}" +
    ".clima-desc{display:flex;flex-direction:column;line-height:1.3}" +
    ".clima-desc b{font-size:1rem;color:#20242a}" +
    ".clima-desc span{color:#5b5b5e;font-size:.84rem}" +
    ".clima-dias{display:flex;gap:1.3rem;margin-left:auto}" +
    ".clima-dia{display:flex;flex-direction:column;align-items:center;gap:.1rem;font-size:.82rem;color:#5b5b5e;min-width:3.4rem}" +
    ".clima-dia b{color:#20242a;font-size:.8rem;text-transform:uppercase;letter-spacing:.06em}" +
    ".clima-dia .e{font-size:1.35rem;line-height:1.2}" +
    ".clima-dia .t{color:#20242a;font-weight:700}" +
    ".clima-dia .ll{color:#1d5fa8;font-size:.75rem}" +
    "@media (max-width:600px){.clima-dias{margin-left:0;width:100%;justify-content:space-between;gap:.4rem}}" +
    /* Canal de WhatsApp arriba, junto a Instagram */
    ".canal-envoltura{text-align:center;flex:1 1 100%;width:100%}" +
    ".canal-arriba{display:inline-flex;align-items:center;gap:.35rem;margin:.45rem auto 0;background:#25d366;color:#fff;text-decoration:none;" +
      "border-radius:999px;padding:.5rem 1.1rem;font:800 .82rem 'Plus Jakarta Sans',system-ui,sans-serif}" +
    ".canal-arriba:hover{background:#1da851}" +
    ".canal-corto{display:none}" +
    "@media (max-width:600px){.banda-instagram .canal-envoltura{flex:0 0 auto;width:auto}" +
      ".canal-arriba{margin:0;font-size:.76rem;padding:.42rem .85rem}.canal-corto{display:inline}.canal-largo{display:none}}" +
    /* Hace X */
    ".hace{font-weight:700}" +
    /* Sumate */
    ".sumate{margin:2.2rem 0 0;background:#fff;border:1px solid #e4e1da;border-radius:10px;padding:1.2rem 1.3rem}" +
    ".sumate h2{font-family:'Playfair Display',Georgia,serif;font-weight:800;font-size:1.3rem;margin:0 0 .3rem;color:#131313}" +
    ".sumate p{margin:0 0 .9rem;color:#5b5b5e;font-size:.93rem;line-height:1.5}" +
    ".sumate-botones{display:flex;flex-wrap:wrap;gap:.6rem}" +
    ".sumate-botones a{display:inline-flex;align-items:center;gap:.45rem;text-decoration:none;font:700 .88rem 'Plus Jakarta Sans',system-ui,sans-serif;padding:.65rem 1.05rem;border-radius:999px;border:1.5px solid #d9d5cc;color:#1e1e20;background:#fff}" +
    ".sumate-botones a:hover{border-color:#1e1e20}" +
    ".sumate-botones a.ws{background:#25d366;border-color:#25d366;color:#fff}" +
    ".sumate-botones a.ws:hover{background:#1da851;border-color:#1da851}" +
    "@media (max-width:560px){.sumate-botones a{width:100%;justify-content:center}}" +
    /* Lo más leído */
    ".mas-leidas{margin:2.2rem 0 0}" +
    ".mas-leidas h2{font-family:'Playfair Display',Georgia,serif;font-weight:800;font-size:1.45rem;margin:0 0 .9rem;color:#131313;display:flex;align-items:center;gap:.6rem}" +
    ".mas-leidas h2::before{content:'';width:8px;height:24px;background:#c8102e}" +
    ".mas-leidas ol{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:.2rem 1.6rem;counter-reset:n}" +
    ".mas-leidas li{counter-increment:n;border-top:1px solid #e4e1da}" +
    ".mas-leidas a{display:grid;grid-template-columns:2.2rem 1fr;gap:.3rem;padding:.85rem 0;text-decoration:none;color:#131313}" +
    ".mas-leidas a::before{content:counter(n);font:800 1.7rem 'Playfair Display',Georgia,serif;color:#c8102e;line-height:1}" +
    ".mas-leidas .cat{display:block;color:#c8102e;font-weight:800;font-size:.66rem;letter-spacing:.14em;text-transform:uppercase;margin-bottom:.2rem}" +
    ".mas-leidas h3{font-family:'Playfair Display',Georgia,serif;font-weight:800;font-size:1rem;line-height:1.25;margin:0}" +
    ".mas-leidas a:hover h3{color:#9a0b23}" +
    /* Para el canal */
    ".pc-ayuda{color:#5b5b5e;font-size:.93rem;line-height:1.5;margin:.2rem 0 1rem}" +
    ".pc-abrir{display:inline-flex;align-items:center;gap:.4rem;background:#25d366;color:#fff;text-decoration:none;border-radius:999px;padding:.6rem 1.1rem;font:800 .9rem 'Plus Jakarta Sans',system-ui,sans-serif;margin-bottom:1.2rem}" +
    ".pc-dia{font-family:'Playfair Display',Georgia,serif;font-weight:800;font-size:1.2rem;margin:1.6rem 0 .6rem;color:#131313}" +
    ".pc-nota{background:#fff;border:1px solid #e4e1da;border-radius:10px;padding:.9rem 1rem;margin:0 0 .7rem}" +
    ".pc-nota.enviada{opacity:.55}" +
    ".pc-texto{white-space:pre-wrap;font-size:.92rem;line-height:1.45;color:#1e1e20;margin:0 0 .7rem;word-break:break-word}" +
    ".pc-acciones{display:flex;align-items:center;gap:.6rem;flex-wrap:wrap}" +
    ".pc-copiar{border:0;border-radius:999px;background:#c8102e;color:#fff;font:800 .9rem 'Plus Jakarta Sans',system-ui,sans-serif;padding:.6rem 1.2rem;cursor:pointer}" +
    ".pc-copiar.ok{background:#1c7a45}" +
    ".pc-estado{color:#1c7a45;font-weight:700;font-size:.82rem}" +
    ".pc-marca{display:inline-block;font:800 .62rem 'Plus Jakarta Sans',system-ui,sans-serif;letter-spacing:.12em;text-transform:uppercase;color:#fff;background:#c8102e;border-radius:3px;padding:.22rem .45rem;margin-bottom:.5rem}" +
    /* Buscador */
    ".buscador form{display:flex;gap:.5rem;margin:1rem 0 .6rem}" +
    ".buscador input{flex:1;min-width:0;font:500 1.05rem 'Plus Jakarta Sans',system-ui,sans-serif;padding:.8rem 1rem;border:1.5px solid #cfcbc2;border-radius:999px;background:#fff;color:#1e1e20}" +
    ".buscador input:focus{outline:none;border-color:#c8102e;box-shadow:0 0 0 3px rgba(200,16,46,.15)}" +
    ".buscador button{font:800 .92rem 'Plus Jakarta Sans',system-ui,sans-serif;padding:.8rem 1.2rem;border:0;border-radius:999px;background:#c8102e;color:#fff;cursor:pointer}" +
    ".buscador-estado{color:#5b5b5e;font-size:.9rem;margin:0 0 1rem}" +
    ".buscador-lista{display:grid;gap:0}" +
    ".buscador-item{display:grid;grid-template-columns:minmax(0,1fr) 110px;gap:1rem;padding:1rem 0;border-top:1px solid #e4e1da;text-decoration:none;color:#131313}" +
    ".buscador-item .cat{color:#c8102e;font-weight:800;font-size:.66rem;letter-spacing:.14em;text-transform:uppercase}" +
    ".buscador-item .f{color:#6b6862;font-size:.78rem;margin-left:.5rem}" +
    ".buscador-item h3{font-family:'Playfair Display',Georgia,serif;font-weight:800;font-size:1.08rem;line-height:1.25;margin:.25rem 0}" +
    ".buscador-item p{margin:0;color:#5b5b5e;font-size:.88rem;line-height:1.45}" +
    ".buscador-item img{width:110px;height:82px;object-fit:cover;border-radius:6px;background:#e9e6df}" +
    ".buscador-item:hover h3{color:#9a0b23}" +
    "@media (max-width:560px){.buscador-item{grid-template-columns:minmax(0,1fr) 84px}.buscador-item img{width:84px;height:84px}.buscador-item p{display:none}}";
  var st = document.createElement("style");
  st.textContent = css;
  document.head.appendChild(st);

  /* ---------------- El tiempo en Alcorta (portada) ---------------- */
  var CLIMA = {
    0: ["☀️", "Despejado"], 1: ["🌤️", "Mayormente despejado"], 2: ["⛅", "Parcialmente nublado"], 3: ["☁️", "Nublado"],
    45: ["🌫️", "Niebla"], 48: ["🌫️", "Niebla"], 51: ["🌦️", "Llovizna débil"], 53: ["🌦️", "Llovizna"], 55: ["🌦️", "Llovizna intensa"],
    56: ["🌧️", "Llovizna helada"], 57: ["🌧️", "Llovizna helada"], 61: ["🌧️", "Lluvia débil"], 63: ["🌧️", "Lluvia"], 65: ["🌧️", "Lluvia fuerte"],
    66: ["🌧️", "Lluvia helada"], 67: ["🌧️", "Lluvia helada"], 71: ["🌨️", "Nevada débil"], 73: ["🌨️", "Nevada"], 75: ["🌨️", "Nevada fuerte"],
    77: ["🌨️", "Nieve"], 80: ["🌦️", "Chaparrones"], 81: ["🌦️", "Chaparrones"], 82: ["⛈️", "Chaparrones fuertes"], 85: ["🌨️", "Nieve"],
    86: ["🌨️", "Nieve"], 95: ["⛈️", "Tormenta"], 96: ["⛈️", "Tormenta con granizo"], 99: ["⛈️", "Tormenta con granizo"]
  };
  var DIAS = ["Dom", "Lun", "Mar", "Mié", "Jue", "Vie", "Sáb"];
  function climaDe(c, dia) {
    var x = CLIMA[c] || ["🌡️", ""];
    if (dia === 0 && (c === 0 || c === 1)) return ["🌙", c === 0 ? "Despejado" : "Mayormente despejado"];
    return x;
  }
  function pintarClima(d) {
    var banda = $(".banda-clima");
    if (!banda || !d || !d.current || !d.daily) { if (banda) banda.remove(); return; }
    var a = d.current, c = climaDe(a.weather_code, a.is_day);
    var dias = "";
    for (var i = 1; i < Math.min(4, d.daily.time.length); i++) {
      var f = new Date(d.daily.time[i] + "T12:00:00");
      var cd = climaDe(d.daily.weather_code[i], 1);
      var ll = d.daily.precipitation_probability_max ? d.daily.precipitation_probability_max[i] : null;
      dias += '<div class="clima-dia" title="' + esc(cd[1]) + '"><b>' + DIAS[f.getDay()] + '</b><span class="e" aria-hidden="true">' + cd[0] + "</span>" +
        '<span class="t">' + Math.round(d.daily.temperature_2m_max[i]) + "° / " + Math.round(d.daily.temperature_2m_min[i]) + "°</span>" +
        (ll != null ? '<span class="ll">💧 ' + ll + "%</span>" : "") + "</div>";
    }
    $(".clima", banda).innerHTML =
      '<div class="clima-etiqueta"><span class="clima-icono" aria-hidden="true">🌡</span> El tiempo en Alcorta</div>' +
      '<div class="clima-ahora"><span class="clima-emoji" aria-hidden="true">' + c[0] + '</span><span class="clima-temp">' + Math.round(a.temperature_2m) + "°</span>" +
      '<span class="clima-desc"><b>' + esc(c[1]) + "</b><span>Máx. " + Math.round(d.daily.temperature_2m_max[0]) + "° · Mín. " + Math.round(d.daily.temperature_2m_min[0]) +
      "° · Humedad " + Math.round(a.relative_humidity_2m) + "% · Viento " + Math.round(a.wind_speed_10m) + " km/h</span></span></div>" +
      '<div class="clima-dias">' + dias + "</div>";
    banda.hidden = false;
  }
  function iniciarClima(forzar) {
    var farmacia = $(".banda-farmacia");
    if ((!esPortada && forzar !== true) || !farmacia || $(".banda-clima")) return;
    var banda = document.createElement("div");
    banda.className = "banda-clima";
    if (forzar === true) banda.id = "s-clima";
    banda.hidden = true;
    banda.innerHTML = '<div class="contenedor"><section class="clima" aria-label="El tiempo en Alcorta"></section></div>';
    farmacia.parentNode.insertBefore(banda, farmacia);
    var g = leerGuardado("portal-clima");
    if (g && Date.now() - g.t < 30 * 60 * 1000) { pintarClima(g.d); return; }
    traer("https://api.open-meteo.com/v1/forecast?latitude=" + LAT + "&longitude=" + LON +
      "&current=temperature_2m,relative_humidity_2m,wind_speed_10m,weather_code,is_day" +
      "&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max" +
      "&timezone=America%2FArgentina%2FBuenos_Aires&forecast_days=4")
      .then(function (d) { guardar("portal-clima", { t: Date.now(), d: d }); pintarClima(d); })
      .catch(function () { if (g) pintarClima(g.d); else banda.remove(); });
  }

  // La página /servicios lo pide cuando ya puso la farmacia (los datos los toma de la portada).
  window.namClima = function () { iniciarClima(true); };

  /* ---------------- "Hace 2 h" ---------------- */
  var HORAS = null;
  function hace(iso) {
    if (!iso || iso.length < 11) return "";
    var t = Date.parse(iso);
    if (isNaN(t)) return "";
    var min = Math.floor((Date.now() - t) / 60000);
    if (min < 0 || min >= 24 * 60) return "";
    if (min < 1) return "Recién";
    if (min < 60) return "Hace " + min + " min";
    return "Hace " + Math.floor(min / 60) + " h";
  }
  function ponerHace(el, iso, agregar) {
    var txt = hace(iso);
    if (!el.hasAttribute("data-fecha")) el.setAttribute("data-fecha", el.textContent);
    var orig = el.getAttribute("data-fecha");
    var nuevo = txt ? (agregar ? orig + ' · <span class="hace">' + txt + "</span>" : '<span class="hace">' + txt + "</span>") : esc(orig);
    if (el.innerHTML !== nuevo) { el.innerHTML = nuevo; if (txt && !agregar) el.title = orig; }
  }
  function marcarHoras() {
    if (!HORAS) return;
    $$("[data-nota]").forEach(function (b) {
      var iso = HORAS[b.getAttribute("data-nota")];
      if (!iso) return;
      var f = $(".fecha-tapa", b) || $(".meta span:last-child", b);
      if (f) ponerHace(f, iso, false);
      var c = b.classList.contains("tapa-sec") ? $(".cat", b) : null;
      if (c) ponerHace(c, iso, true);
    });
    $$(".alcorta-card").forEach(function (a) {
      var id = (a.getAttribute("href") || "").split("/").pop();
      var f = $(".cuando", a);
      if (HORAS[id] && f) ponerHace(f, HORAS[id], false);
    });
    if (idNota && HORAS[idNota]) {
      var m = $(".articulo .meta span:nth-child(2)");
      if (m) ponerHace(m, HORAS[idNota], true);
    }
  }
  function iniciarHoras() {
    traer("/horas.json").then(function (h) {
      HORAS = h || {};
      marcarHoras();
      setInterval(marcarHoras, 60000);
      var pendiente = false;
      new MutationObserver(function () {
        if (pendiente) return;
        pendiente = true;
        setTimeout(function () { pendiente = false; marcarHoras(); }, 150);
      }).observe(document.body, { childList: true, subtree: true });
    }).catch(function () {});
  }

  /* ---------------- Bloque "Sumate" ---------------- */
  function bloqueSumate() {
    var msj = encodeURIComponent("Hola! Les mando una noticia/foto para Noticias Alcorta y Zona: ");
    var s = document.createElement("section");
    s.className = "sumate";
    s.setAttribute("aria-label", "Sumate a Noticias Alcorta y Zona");
    s.innerHTML =
      "<h2>¿Viste algo en Alcorta o la zona?</h2>" +
      "<p>Mandanos tu noticia, foto o video por WhatsApp. Y seguinos para enterarte primero.</p>" +
      '<div class="sumate-botones">' +
        '<a class="ws" data-sumate="noticia" href="https://wa.me/' + WHATSAPP + "?text=" + msj + '" target="_blank" rel="noopener">📣 Mandanos tu noticia</a>' +
        (CANAL_WHATSAPP ? '<a data-sumate="canal" href="' + esc(CANAL_WHATSAPP) + '" target="_blank" rel="noopener">💬 Seguí el canal de WhatsApp</a>' : "") +
        '<a data-sumate="tiktok" href="' + TIKTOK + '" target="_blank" rel="noopener">🎵 Seguinos en TikTok</a>' +
        '<a data-sumate="google" href="https://www.google.com/preferences/favorites?q=' + SITIO + '" target="_blank" rel="noopener">⭐ Agreganos a tus favoritos de Google</a>' +
      "</div>";
    s.addEventListener("click", function (e) {
      var a = e.target.closest("[data-sumate]");
      if (a) evento("sumate_" + a.getAttribute("data-sumate"));
    });
    return s;
  }
  function iniciarSumate() {
    if ($(".sumate")) return;
    if (idNota) {
      var seguir = $("section.seguir");
      var art = $("article.articulo");
      if (seguir) seguir.parentNode.insertBefore(bloqueSumate(), seguir);
      else if (art) art.appendChild(bloqueSumate());
    } else if (esPortada) {
      var verTodas = $('main a[href="/archivo"]');
      var p = verTodas ? verTodas.closest("p") : null;
      if (p) p.parentNode.insertBefore(bloqueSumate(), p.nextSibling);
    }
  }

  /* ---------------- Lo más leído ---------------- */
  function iniciarMasLeidas() {
    if (!esPortada && !idNota) return;
    traer("/mas-leidas.json").then(function (d) {
      var lista = ((d && d.notas) || []).filter(function (n) { return n.id !== idNota; }).slice(0, 5);
      if (lista.length < 3 || $(".mas-leidas")) return;
      var s = document.createElement("section");
      s.className = "mas-leidas";
      s.setAttribute("aria-label", "Lo más leído");
      s.innerHTML = "<h2>Lo más leído</h2><ol>" + lista.map(function (n) {
        return '<li><a href="/notas/' + esc(n.id) + '"><span><span class="cat">' + esc(n.categoria) + "</span><h3>" + esc(n.titulo) + "</h3></span></a></li>";
      }).join("") + "</ol>";
      if (esPortada) {
        var t = $$(".seccion-titulo").filter(function (x) { return /Últimas noticias/.test(x.textContent); })[0];
        if (t) t.parentNode.insertBefore(s, t); else return;
        s.style.marginBottom = "2.2rem";
      } else {
        var seguir = $("section.seguir");
        if (seguir) seguir.parentNode.insertBefore(s, seguir); else return;
      }
      s.addEventListener("click", function (e) { if (e.target.closest("a")) evento("mas_leidas_clic"); });
    }).catch(function () {});
  }

  /* ---------------- Buscador (/buscar) ---------------- */
  function normal(t) { return String(t || "").toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, ""); }
  function iniciarBuscador() {
    var caja = document.getElementById("buscador");
    if (!caja) return;
    caja.className = "buscador";
    caja.innerHTML =
      '<form role="search"><input type="search" name="q" placeholder="Buscá por pueblo, tema o palabra…" aria-label="Buscar noticias" autocomplete="off" />' +
      '<button type="submit">Buscar</button></form><p class="buscador-estado" aria-live="polite"></p><div class="buscador-lista"></div>';
    var input = $("input", caja), estado = $(".buscador-estado", caja), listaEl = $(".buscador-lista", caja);
    var NOTAS = null, espera = null;
    function buscar(q, registrar) {
      if (!NOTAS) return;
      var palabras = normal(q).split(/\s+/).filter(function (p) { return p.length > 1; });
      try { history.replaceState(null, "", q ? "?q=" + encodeURIComponent(q) : location.pathname); } catch (e) {}
      if (!palabras.length) { estado.textContent = "Escribí una palabra para buscar entre las " + NOTAS.length + " notas del portal."; listaEl.innerHTML = ""; return; }
      var res = NOTAS.filter(function (n) { return palabras.every(function (p) { return n._t.indexOf(p) !== -1; }); });
      res.sort(function (a, b) {
        var ta = palabras.filter(function (p) { return a._tit.indexOf(p) !== -1; }).length;
        var tb = palabras.filter(function (p) { return b._tit.indexOf(p) !== -1; }).length;
        return tb - ta || (b.f || "").localeCompare(a.f || "");
      });
      estado.textContent = res.length ? (res.length === 1 ? "1 nota encontrada" : res.length + " notas encontradas") + (res.length > 40 ? " (te mostramos las 40 primeras)" : "") :
        "No encontramos notas con esas palabras. Probá con otra.";
      listaEl.innerHTML = res.slice(0, 40).map(function (n) {
        return '<a class="buscador-item" href="/notas/' + esc(n.i) + '"><span><span class="cat">' + esc(n.c) + '</span><span class="f">' + esc(n.d) + "</span>" +
          "<h3>" + esc(n.t) + "</h3><p>" + esc(n.b) + '</p></span><img src="' + esc(n.img) + '" alt="" loading="lazy" /></a>';
      }).join("");
      if (registrar) evento("buscar", { search_term: q, resultados: res.length });
    }
    $("form", caja).addEventListener("submit", function (e) { e.preventDefault(); buscar(input.value.trim(), true); input.blur(); });
    input.addEventListener("input", function () { clearTimeout(espera); espera = setTimeout(function () { buscar(input.value.trim(), false); }, 200); });
    var q0 = new URLSearchParams(location.search).get("q") || "";
    input.value = q0;
    estado.textContent = "Cargando notas…";
    traer("/buscar.json").then(function (d) {
      NOTAS = d.map(function (n) { n._tit = normal(n.t); n._t = normal(n.t + " " + n.b + " " + n.c); return n; });
      buscar(q0, !!q0);
      if (!q0) input.focus();
    }).catch(function () { estado.textContent = "No se pudo cargar el buscador. Probá de nuevo en un rato."; });
  }

  function iniciarCanalArriba() {
    var ig = $(".banda-instagram .btn-instagram");
    if (!CANAL_WHATSAPP || !ig || $(".canal-arriba")) return;
    var env = document.createElement("div");
    env.className = "canal-envoltura";
    env.innerHTML = '<a class="canal-arriba" href="' + esc(CANAL_WHATSAPP) + '" target="_blank" rel="noopener">💬 ' +
      '<span class="canal-largo">Seguí nuestro canal de WhatsApp</span><span class="canal-corto">Canal WhatsApp</span></a>';
    ig.parentNode.appendChild(env);
    var c = ig.parentNode;
    if (getComputedStyle(c).display.indexOf("flex") !== -1) { c.style.flexWrap = "wrap"; c.style.justifyContent = "center"; }
    env.firstChild.addEventListener("click", function () { evento("sumate_canal", { lugar: "arriba" }); });
  }

  /* ---------------- Para el canal (/para-el-canal, página privada) ---------------- */
  function copiarTexto(txt) {
    if (navigator.clipboard && window.isSecureContext) return navigator.clipboard.writeText(txt);
    return new Promise(function (ok, mal) {
      var ta = document.createElement("textarea");
      ta.value = txt; ta.setAttribute("readonly", ""); ta.style.position = "fixed"; ta.style.opacity = "0";
      document.body.appendChild(ta); ta.select(); ta.setSelectionRange(0, txt.length);
      var r = false; try { r = document.execCommand("copy"); } catch (e) {}
      document.body.removeChild(ta); r ? ok() : mal();
    });
  }
  function iniciarParaCanal() {
    var caja = document.getElementById("para-canal");
    if (!caja) return;
    var enviadas = leerGuardado("portal-canal-enviadas") || {};
    caja.innerHTML = '<p class="pc-ayuda">Tocá <b>Copiar</b>, abrí el canal, pegá y enviá. WhatsApp arma solo la vista previa con la foto. ' +
      "Las que ya copiaste quedan más claras.</p>" +
      (CANAL_WHATSAPP ? '<a class="pc-abrir" href="' + esc(CANAL_WHATSAPP) + '" target="_blank" rel="noopener">💬 Abrir el canal</a>' : "") +
      '<div class="pc-lista"><p class="pc-ayuda">Cargando notas…</p></div>';
    var listaEl = $(".pc-lista", caja);
    var reco = traer("/recomendados.json").catch(function () { return { productos: [] }; });
    traer("/buscar.json").then(function (d) {
      var limite = Date.now() - 48 * 3600 * 1000;
      var notas = d.filter(function (n) { var t = Date.parse(n.f); return !isNaN(t) && t >= limite; });
      if (!notas.length) notas = d.slice(0, 10);
      var hoy = new Date().toDateString();
      var grupos = [["Hoy", []], ["Ayer y antes", []]];
      notas.forEach(function (n) { (new Date(Date.parse(n.f)).toDateString() === hoy ? grupos[0][1] : grupos[1][1]).push(n); });
      grupos.forEach(function (g) {
        g[1].sort(function (a, b) { return (b.c === "Alcorta") - (a.c === "Alcorta"); });
      });
      listaEl.innerHTML = grupos.filter(function (g) { return g[1].length; }).map(function (g) {
        return '<h2 class="pc-dia">' + g[0] + "</h2>" + g[1].map(function (n) {
          var alc = n.c === "Alcorta";
          var txt = (alc ? "📍 " : "📰 ") + "*" + n.t + "*\n" + n.b + "\n👉 https://" + SITIO + "/notas/" + n.i +
            "?utm_source=whatsapp&utm_medium=canal";
          return '<div class="pc-nota' + (enviadas[n.i] ? " enviada" : "") + '" data-id="' + esc(n.i) + '">' +
            (alc ? '<span class="pc-marca">Alcorta · mandala primero</span>' : "") +
            '<p class="pc-texto">' + esc(txt) + "</p>" +
            '<div class="pc-acciones"><button class="pc-copiar" type="button">Copiar</button>' +
            '<span class="pc-estado">' + (enviadas[n.i] ? "Ya la copiaste" : "") + "</span></div></div>";
        }).join("");
      }).join("");
      return reco.then(function (r) {
        // Recomendados (enlaces de afiliado): un mensaje para copiar al canal, con hasta 3 productos.
        var hoyIso = new Date().toISOString().slice(0, 10);
        var prods = (r.productos || []).filter(function (p) {
          return p.activo !== false && p.link && p.titulo && (!p.desde || p.desde <= hoyIso) && (!p.hasta || p.hasta >= hoyIso);
        }).slice(0, 3);
        if (!prods.length) return;
        var txt = "🛒 *Recomendados de la semana*\n" + prods.map(function (p) {
          return "• " + p.titulo + (p.precio ? " — " + p.precio : "") + "\n👉 " + p.link;
        }).join("\n") + "\nMás en https://" + SITIO + "/recomendados\n(Enlaces de afiliado: si comprás desde acá, el portal recibe una comisión.)";
        listaEl.insertAdjacentHTML("beforeend", '<h2 class="pc-dia">Recomendados</h2><div class="pc-nota" data-id="recomendados">' +
          '<p class="pc-texto">' + esc(txt) + '</p><div class="pc-acciones"><button class="pc-copiar" type="button">Copiar</button>' +
          '<span class="pc-estado"></span></div></div>');
      });
    }).then(function () {
      $$(".pc-copiar", listaEl).forEach(function (b) {
        b.addEventListener("click", function () {
          var nota = b.closest(".pc-nota"), id = nota.getAttribute("data-id");
          copiarTexto($(".pc-texto", nota).textContent).then(function () {
            b.textContent = "✓ Copiado"; b.classList.add("ok");
            setTimeout(function () { b.textContent = "Copiar"; b.classList.remove("ok"); }, 2500);
            nota.classList.add("enviada"); $(".pc-estado", nota).textContent = "Ya la copiaste";
            enviadas[id] = Date.now();
            var corte = Date.now() - 7 * 86400000;
            Object.keys(enviadas).forEach(function (k) { if (enviadas[k] < corte) delete enviadas[k]; });
            guardar("portal-canal-enviadas", enviadas);
            evento("canal_copiar");
          }).catch(function () { b.textContent = "No se pudo copiar"; });
        });
      });
    }).catch(function () { listaEl.innerHTML = '<p class="pc-ayuda">No se pudieron cargar las notas. Probá de nuevo en un rato.</p>'; });
  }

  /* ---------- Comodidad de lectura ----------
     - Menú inferior fijo en el celular: Inicio, Alcorta, Servicios (página /servicios: clima, farmacia,
       cotizaciones y quinielas), Buscar y Modo oscuro. En la PC el botón del modo oscuro va al final
       del menú de secciones. Estilos en <style id="ajustes-portal"> (herramientas/mejoras_paginas.py).
     - Modo oscuro: se guarda en el navegador del lector ("nam-tema"). Si nunca lo tocó, sigue el
       modo del teléfono. El <script id="nam-tema"> del <head> lo aplica antes de dibujar la página.
     - A− / A+ en las notas: tamaño de letra del texto, guardado en "nam-letra". */
  var ICONOS = {
    inicio: '<path d="M3 11.5 12 4l9 7.5"/><path d="M5.5 10v9.5h13V10"/><path d="M10 19.5v-5h4v5"/>',
    alcorta: '<path d="M12 21s-6.5-5.6-6.5-11a6.5 6.5 0 0 1 13 0c0 5.4-6.5 11-6.5 11z"/><circle cx="12" cy="10" r="2.4"/>',
    servicios: '<rect x="4" y="4" width="6.5" height="6.5" rx="1.5"/><rect x="13.5" y="4" width="6.5" height="6.5" rx="1.5"/><rect x="4" y="13.5" width="6.5" height="6.5" rx="1.5"/><rect x="13.5" y="13.5" width="6.5" height="6.5" rx="1.5"/>',
    buscar: '<circle cx="10.5" cy="10.5" r="6"/><path d="m15 15 5 5"/>',
    luna: '<path d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5z"/>',
    sol: '<circle cx="12" cy="12" r="4"/><path d="M12 2.5v2M12 19.5v2M2.5 12h2M19.5 12h2M5.3 5.3l1.4 1.4M17.3 17.3l1.4 1.4M5.3 18.7l1.4-1.4M17.3 6.7l1.4-1.4"/>'
  };
  function svg(n) { return '<svg viewBox="0 0 24 24" aria-hidden="true">' + ICONOS[n] + "</svg>"; }
  function oscuro() { return document.documentElement.classList.contains("oscuro"); }

  function pintarBotonesTema() {
    var os = oscuro();
    $$(".nam-tema").forEach(function (b) {
      b.innerHTML = (b.classList.contains("nam-tema-menu") ? "" : svg(os ? "sol" : "luna")) + (os ? "Modo claro" : "Modo oscuro");
      b.setAttribute("aria-pressed", os ? "true" : "false");
    });
  }
  function cambiarTema() {
    var os = !oscuro();
    document.documentElement.classList.toggle("oscuro", os);
    try { localStorage.setItem("nam-tema", os ? "oscuro" : "claro"); } catch (e) {}
    pintarBotonesTema();
    evento("modo_oscuro", { activo: os ? "si" : "no" });
  }

  function iniciarBarra() {
    if ($(".nam-barra") || !$(".menu-secciones")) return;
    var ruta = location.pathname.replace(/\.html$/, "").replace(/\/$/, "") || "/";
    var enArticulo = esPortada && /^#\/?nota|^#\//.test(location.hash);
    var items = [
      ["/", "inicio", "Inicio", ruta === "/" && !enArticulo],
      ["/seccion/alcorta", "alcorta", "Alcorta", ruta === "/seccion/alcorta"],
      ["/servicios", "servicios", "Servicios", ruta === "/servicios"],
      ["/buscar", "buscar", "Buscar", ruta === "/buscar"]
    ];
    var nav = document.createElement("nav");
    nav.className = "nam-barra";
    nav.setAttribute("aria-label", "Menú principal");
    nav.innerHTML = items.map(function (i) {
      return '<a href="' + i[0] + '" data-ir="' + i[1] + '"' + (i[3] ? ' aria-current="page"' : "") + ">" + svg(i[1]) + i[2] + "</a>";
    }).join("") + '<button type="button" class="nam-tema"></button>';
    document.body.appendChild(nav);
    document.body.classList.add("nam-con-barra");

    // En la PC, el botón del modo oscuro va al final del menú de secciones.
    var menu = $(".menu-secciones .contenedor");
    if (menu && !$(".nam-tema-menu")) {
      var b = document.createElement("button");
      b.type = "button"; b.className = "nam-tema nam-tema-menu";
      menu.appendChild(b);
    }
    $$(".nam-tema").forEach(function (b) { b.addEventListener("click", cambiarTema); });
    pintarBotonesTema();

    $$(".nam-barra a").forEach(function (a) {
      a.addEventListener("click", function (e) {
        evento("menu_inferior", { destino: a.getAttribute("data-ir") });
        if (a.getAttribute("data-ir") === "inicio" && esPortada && !location.hash) { e.preventDefault(); window.scrollTo({ top: 0, behavior: "smooth" }); }
      });
    });

    // Si el lector cambia el modo del teléfono y nunca tocó el botón, el portal lo sigue.
    try {
      matchMedia("(prefers-color-scheme: dark)").addEventListener("change", function (m) {
        if (localStorage.getItem("nam-tema")) return;
        document.documentElement.classList.toggle("oscuro", m.matches); pintarBotonesTema();
      });
    } catch (e) {}
  }

  var LETRAS = [0.9, 1, 1.12, 1.25, 1.4];
  function letraActual() {
    var l = parseFloat(getComputedStyle(document.documentElement).getPropertyValue("--nam-letra")) || 1;
    var mejor = 1; LETRAS.forEach(function (x) { if (Math.abs(x - l) < Math.abs(mejor - l)) mejor = x; });
    return mejor;
  }
  function ponerBotonesLetra() {
    var comp = $(".articulo .compartir");
    if (!comp || $(".articulo .nam-letra")) return;
    var caja = document.createElement("div");
    caja.className = "nam-letra"; caja.setAttribute("role", "group"); caja.setAttribute("aria-label", "Tamaño de letra");
    caja.innerHTML = '<span>Tamaño de letra</span><button type="button" data-d="-1" aria-label="Letra más chica">A−</button>' +
      '<button type="button" data-d="1" aria-label="Letra más grande">A+</button>';
    comp.parentNode.insertBefore(caja, comp.nextSibling);
    function pintar() {
      var i = LETRAS.indexOf(letraActual());
      $('[data-d="-1"]', caja).disabled = i <= 0;
      $('[data-d="1"]', caja).disabled = i >= LETRAS.length - 1;
    }
    $$("button", caja).forEach(function (b) {
      b.addEventListener("click", function () {
        var i = LETRAS.indexOf(letraActual()) + parseInt(b.getAttribute("data-d"), 10);
        i = Math.max(0, Math.min(LETRAS.length - 1, i));
        document.documentElement.style.setProperty("--nam-letra", LETRAS[i]);
        try { localStorage.setItem("nam-letra", String(LETRAS[i])); } catch (e) {}
        pintar();
        evento("tamano_letra", { nivel: String(LETRAS[i]) });
      });
    });
    pintar();
  }
  function iniciarLetra() {
    ponerBotonesLetra();
    // En la portada la nota se abre adentro de la misma página: se ponen los botones cuando aparece.
    var art = $("#articulo");
    if (art && window.MutationObserver) new MutationObserver(ponerBotonesLetra).observe(art, { childList: true });
  }

  /* ---------------- Carril directo de primicias ----------------
     Lo que se sube con subir.py (rama "buzon") se ve al instante, sin esperar a que Cloudflare
     termine de publicar el sitio: en la portada como franja "Recién publicada" y, si el link de la
     nota todavía no existe, la página de error muestra la nota completa. Cuando el sitio termina de
     actualizarse, queda la nota normal y esto no aparece más. Si GitHub no responde, no pasa nada. */
  var REPO = "walterdaniel1969/noticias-alcorta-y-zona";
  function ultimaPrimicia() {
    var g = null;
    try { g = JSON.parse(sessionStorage.getItem("portal-primicia") || "null"); } catch (e) {}
    if (g && Date.now() - g.t < 45000) return Promise.resolve(g.d);
    return traer("https://api.github.com/repos/" + REPO + "/commits/buzon").then(function (c) {
      var arch = (c.files || []).filter(function (f) { return f.status !== "removed"; }).map(function (f) { return f.filename; });
      var j = arch.filter(function (f) { return /^notas\/[a-z0-9-]+\.json$/.test(f); })[0];
      if (!j || !/^[0-9a-f]{40}$/.test(c.sha)) return null;
      var base = "https://raw.githubusercontent.com/" + REPO + "/" + c.sha + "/" + j.replace(/\.json$/, "");
      return traer(base + ".json").then(function (n) {
        return { n: n, fecha: c.commit.committer.date, foto: base + ".jpg", video: arch.indexOf(j.replace(/json$/, "mp4")) !== -1 ? base + ".mp4" : "" };
      });
    }).then(function (d) {
      try { sessionStorage.setItem("portal-primicia", JSON.stringify({ t: Date.now(), d: d })); } catch (e) {}
      return d;
    });
  }
  function iniciarPrimicia() {
    var h1 = $("article.articulo h1");
    var falta = !!idNota && !!h1 && /^No encontramos/.test(h1.textContent);
    if (!esPortada && !falta) return;
    ultimaPrimicia().then(function (p) {
      if (!p || !p.n || !p.n.id || !p.n.titular) return;
      var n = p.n, foto = '<img src="' + esc(p.foto) + '" alt="' + esc(n.alt || n.titular) + '" ';
      if (falta) {
        if (n.id !== idNota) return;
        document.title = n.titular + " — Noticias Alcorta y Zona";
        var art = $("article.articulo");
        art.className = "articulo";
        art.innerHTML = '<a class="volver" href="/">← Volver a la portada</a>' +
          '<div class="meta"><span class="chip">' + esc(n.categoria) + "</span><span>" + esc(hace(p.fecha) || "") + "</span></div>" +
          "<h1>" + esc(n.titular) + '</h1><p class="bajada">' + esc(n.bajada) + "</p><figure>" +
          (p.video ? '<video controls playsinline preload="metadata" style="width:100%" poster="' + esc(p.foto) + '" src="' + esc(p.video) + '"></video>' : foto + 'style="width:100%;height:auto" />') +
          "<figcaption>" + esc((n.pie ? n.pie + " " : "") + "Fuente: " + (n.fuente || "Noticias Alcorta y Zona") + ".") + "</figcaption></figure>" +
          '<div class="texto-nota">' + (n.parrafos || []).map(function (t) { return "<p>" + esc(t) + "</p>"; }).join("") + "</div>" +
          '<a class="volver" href="/" style="margin-top:2rem">← Volver a la portada</a>';
        return;
      }
      if (Date.now() - Date.parse(p.fecha) > 20 * 60000) return;
      if (document.documentElement.innerHTML.indexOf(n.id) !== -1) return; // ya está en la portada
      var tapa = document.getElementById("hero-slot"), a = document.createElement("a");
      a.href = "/notas/" + n.id;
      a.className = "primicia-directa";
      a.setAttribute("style", "display:flex;gap:1rem;align-items:center;margin:1rem 0 1.2rem;padding:.8rem;border-radius:10px;background:#c8102e;color:#fff;text-decoration:none");
      a.innerHTML = foto + 'style="width:96px;height:96px;object-fit:cover;border-radius:6px;flex:none" />' +
        '<span><span style="font:800 .7rem \'Plus Jakarta Sans\',system-ui,sans-serif;letter-spacing:.12em;text-transform:uppercase">Recién publicada</span>' +
        '<span style="display:block;margin-top:.25rem;font:800 1.2rem/1.25 \'Playfair Display\',Georgia,serif">' + esc(n.titular) + "</span></span>";
      tapa.parentNode.insertBefore(a, tapa);
    }).catch(function () {});
  }

  function iniciar() {
    try { iniciarPrimicia(); } catch (e) {}
    try { iniciarBarra(); } catch (e) {}
    try { iniciarLetra(); } catch (e) {}
    iniciarParaCanal();
    iniciarCanalArriba();
    iniciarClima();
    iniciarSumate();
    iniciarMasLeidas();
    iniciarBuscador();
    iniciarHoras();
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", iniciar);
  else iniciar();
})();
