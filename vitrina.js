/* Espacios de publicidad de Noticias Alcorta y Zona (archivo vitrina.js).
   Los nombres (vitrina.js, carpeta vitrina/, clases .vitrina-*) son neutros a propósito: los
   bloqueadores de anuncios de las PC ocultan archivos y clases con "anuncio" o "pub" en el nombre.

   Espacios del sitio:
   - "portada-1"  en la portada, debajo de la noticia principal
   - "portada-2"  en la portada, antes de "Últimas noticias"
   - "nota"       al final de cada nota (en su página y abierta desde la portada)

   Para cargar un anuncio, agregá un objeto a ANUNCIOS:
     {
       anunciante: "Nombre del comercio",      // así aparece en Analytics
       espacio: "portada-1",                    // o "portada-2", "nota", o ["portada-1", "nota"]
       imagen: "/img/vitrina/comercio.jpg",    // horizontal, 1200 × 300 px
       imagenMovil: "/img/vitrina/comercio-movil.jpg", // opcional, 800 × 500 px
       html: "/vitrina/comercio.html",         // en vez de imagen: anuncio animado en HTML
                                                //   (mismas proporciones: 4:1 en PC, 8:5 en celular)
       demo: true,                              // opcional: solo se ve abriendo el sitio con ?demo=1
       link: "https://wa.me/549...",            // adónde lleva al tocarlo
       desde: "2026-12-01",                     // opcional, primer día
       hasta: "2026-12-31"                      // opcional, último día
     }
   Si hay varios anuncios para el mismo espacio, se van turnando al azar.
   Si un espacio no tiene anuncio, muestra el aviso "Tu comercio, acá".

   Analytics recibe "ver_anuncio" (se vio en pantalla) y "clic_anuncio" (lo tocaron),
   con el nombre del anunciante y el espacio. */
var ANUNCIOS = [
  {
    anunciante: "elverdazcoverde",
    espacio: ["portada-1", "portada-2", "nota"],
    html: "/vitrina/elverdazcoverde.html",
    tamano: "grande",
    desde: "2026-12-05",
    hasta: "2027-01-05"
  },
  {
    anunciante: "NODO Fibra (ejemplo)",
    espacio: "portada-1",
    html: "/vitrina/nodo-fibra.html",
    demo: true
  }
];

(function () {
  var WHATSAPP = "5493465533243";
  var MENSAJE = "Hola! Quiero información para anunciar en Noticias Alcorta y Zona.";

  var css =
    ".vitrina{margin:1.6rem 0;font-family:'Plus Jakarta Sans',system-ui,-apple-system,'Segoe UI',sans-serif}" +
    ".vitrina:empty{display:none}" +
    ".vitrina-etq{display:block;font-size:.66rem;letter-spacing:.14em;text-transform:uppercase;color:#8a877f;margin:0 0 .4rem}" +
    ".vitrina-pieza{display:block;border-radius:8px;overflow:hidden;border:1px solid #e4e1da;background:#fff;line-height:0}" +
    ".vitrina-pieza img{display:block;width:100%;height:auto}" +
    ".vitrina-html{aspect-ratio:4/1}.vitrina-html iframe{display:block;width:100%;height:100%;border:0}" +
    "@media (max-width:600px){.vitrina-html{aspect-ratio:8/5}}" +
    ".vitrina-html.vitrina-grande{aspect-ratio:3/1}@media (max-width:600px){.vitrina-html.vitrina-grande{aspect-ratio:1/1}}" +
    ".vitrina-libre{display:flex;align-items:center;justify-content:space-between;gap:1.2rem;flex-wrap:wrap;" +
      "text-decoration:none;color:#1e1e20;background:#fff;border:1px solid #e4e1da;border-left:5px solid #c8102e;" +
      "border-radius:8px;padding:1.15rem 1.3rem;transition:box-shadow .2s}" +
    ".vitrina-libre:hover{box-shadow:0 14px 34px rgba(19,19,19,.09)}" +
    ".vitrina-libre-titulo{font-family:'Playfair Display',Georgia,serif;font-weight:800;font-size:1.45rem;line-height:1.15;margin:0 0 .25rem;color:#131313}" +
    ".vitrina-libre-texto{margin:0;font-size:.93rem;line-height:1.45;color:#5b5b5e;max-width:46ch}" +
    ".vitrina-libre-boton{flex:none;display:inline-flex;align-items:center;gap:.45rem;background:#c8102e;color:#fff;" +
      "font-weight:700;font-size:.9rem;padding:.7rem 1.1rem;border-radius:999px;white-space:nowrap}" +
    ".vitrina-libre:hover .vitrina-libre-boton{background:#9a0b23}" +
    "@media (max-width:560px){.vitrina-libre{padding:1rem 1.05rem}.vitrina-libre-titulo{font-size:1.25rem}.vitrina-libre-boton{width:100%;justify-content:center}}";

  var estilo = document.createElement("style");
  estilo.textContent = css;
  document.head.appendChild(estilo);

  function hoy() {
    var d = new Date();
    return d.getFullYear() + "-" + ("0" + (d.getMonth() + 1)).slice(-2) + "-" + ("0" + d.getDate()).slice(-2);
  }

  var DEMO = /[?&]demo=1\b/.test(location.search);

  function vigentes(espacio) {
    var h = hoy();
    return ANUNCIOS.filter(function (a) {
      var esp = [].concat(a.espacio || []);
      return esp.indexOf(espacio) !== -1 && (a.imagen || a.html) && (!a.demo || DEMO) && (!a.desde || a.desde <= h) && (!a.hasta || a.hasta >= h);
    });
  }

  function esc(s) {
    return String(s || "").replace(/[&<>"]/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c];
    });
  }

  function html(espacio) {
    var lista = vigentes(espacio);
    if (lista.length) {
      var a = lista[Math.floor(Math.random() * lista.length)];
      if (a.html) {
        return '<span class="vitrina-etq">Publicidad</span>' +
          '<div class="vitrina-pieza vitrina-html' + (a.tamano === "grande" ? " vitrina-grande" : "") + '" data-anunciante="' + esc(a.anunciante) + '" data-ubicacion="' + espacio + '">' +
          '<iframe src="' + esc(a.html) + '" title="Publicidad: ' + esc(a.anunciante) + '" loading="lazy" scrolling="no"></iframe></div>';
      }
      var img = a.imagenMovil
        ? '<picture><source media="(max-width:600px)" srcset="' + esc(a.imagenMovil) + '"><img src="' + esc(a.imagen) + '" alt="' + esc(a.anunciante) + '" loading="lazy"></picture>'
        : '<img src="' + esc(a.imagen) + '" alt="' + esc(a.anunciante) + '" loading="lazy">';
      return '<span class="vitrina-etq">Publicidad</span>' +
        '<a class="vitrina-pieza" href="' + esc(a.link || "#") + '" target="_blank" rel="noopener sponsored" ' +
        'data-anunciante="' + esc(a.anunciante) + '" data-ubicacion="' + espacio + '">' + img + "</a>";
    }
    return '<span class="vitrina-etq">Publicidad</span>' +
      '<a class="vitrina-libre" href="https://wa.me/' + WHATSAPP + "?text=" + encodeURIComponent(MENSAJE) + '" target="_blank" rel="noopener" ' +
      'data-anunciante="Espacio libre" data-ubicacion="' + espacio + '">' +
        "<span><p class=\"vitrina-libre-titulo\">Tu comercio, acá.</p>" +
        '<p class="vitrina-libre-texto">Llegá todos los días a los vecinos de Alcorta y la zona. Anunciá en el portal y en nuestras redes.</p></span>' +
        '<span class="vitrina-libre-boton">Consultar por WhatsApp</span>' +
      "</a>";
  }

  var observador = "IntersectionObserver" in window
    ? new IntersectionObserver(function (entradas) {
        entradas.forEach(function (e) {
          if (!e.isIntersecting) return;
          observador.unobserve(e.target);
          if (typeof window.gtag === "function") {
            window.gtag("event", "ver_anuncio", {
              anunciante: e.target.getAttribute("data-anunciante"),
              ubicacion: e.target.getAttribute("data-ubicacion")
            });
          }
        });
      }, { threshold: 0.5 })
    : null;

  function mostrar() {
    var espacios = document.querySelectorAll(".vitrina[data-espacio]:not([data-listo])");
    for (var i = 0; i < espacios.length; i++) {
      var el = espacios[i];
      el.setAttribute("data-listo", "1");
      el.innerHTML = html(el.getAttribute("data-espacio"));
      var link = el.querySelector("[data-anunciante]");
      if (link && observador) observador.observe(link);
    }
  }

  // Los anuncios en HTML avisan desde su iframe cuando los tocan.
  window.addEventListener("message", function (ev) {
    if (ev.origin !== location.origin || !ev.data || ev.data.nam !== "clic_anuncio") return;
    var marcos = document.querySelectorAll(".vitrina-html iframe");
    for (var i = 0; i < marcos.length; i++) {
      if (marcos[i].contentWindow !== ev.source) continue;
      var caja = marcos[i].parentNode;
      if (typeof window.gtag === "function") {
        window.gtag("event", "clic_anuncio", {
          anunciante: caja.getAttribute("data-anunciante"),
          ubicacion: caja.getAttribute("data-ubicacion")
        });
      }
    }
  });

  window.namAnuncios = function () { mostrar(); window.namRecomendados && window.namRecomendados(); };
  mostrar();
})();

/* ---- Recomendados (enlaces de afiliado, por ejemplo Mercado Libre) ----
   Los productos se cargan desde el panel /cargar-recomendados, que guarda la lista en /recomendados.json.
   Se muestran:
   - en cada nota, debajo de la publicidad paga (3 productos al azar)
   - en la página Servicios, en el bloque <div class="vitrina-reco" data-cantidad="12">
   Si la lista está vacía, no se muestra nada. Analytics recibe "clic_recomendado". */
(function () {
  var lista = null, pedido = null;

  var css =
    ".vitrina-reco{margin:1.4rem 0;font-family:'Plus Jakarta Sans',system-ui,-apple-system,'Segoe UI',sans-serif}" +
    ".vitrina-reco:empty{display:none}" +
    ".vitrina-reco-cabeza{display:flex;align-items:baseline;justify-content:space-between;gap:.6rem;flex-wrap:wrap;margin:0 0 .55rem}" +
    ".vitrina-reco-titulo{font-family:'Playfair Display',Georgia,serif;font-weight:800;font-size:1.25rem;color:#131313;margin:0}" +
    ".vitrina-reco-aviso{font-size:.72rem;color:#8a877f;margin:0}" +
    ".vitrina-reco-grilla{display:grid;grid-template-columns:repeat(auto-fill,minmax(170px,1fr));gap:.8rem}" +
    "@media (max-width:600px){.vitrina-reco-grilla{display:flex;overflow-x:auto;scroll-snap-type:x mandatory;padding-bottom:.4rem}" +
      ".vitrina-reco-item{flex:0 0 62%;scroll-snap-align:start}}" +
    ".vitrina-reco-item{display:flex;flex-direction:column;text-decoration:none;color:#1e1e20;background:#fff;" +
      "border:1px solid #e4e1da;border-radius:10px;overflow:hidden;transition:box-shadow .2s}" +
    ".vitrina-reco-item:hover{box-shadow:0 12px 28px rgba(19,19,19,.09)}" +
    ".vitrina-reco-foto{aspect-ratio:1/1;background:#fff;display:flex;align-items:center;justify-content:center;border-bottom:1px solid #efece6}" +
    ".vitrina-reco-foto img{max-width:88%;max-height:88%;object-fit:contain}" +
    ".vitrina-reco-cuerpo{padding:.65rem .75rem .8rem;display:flex;flex-direction:column;gap:.3rem;flex:1}" +
    ".vitrina-reco-nombre{font-size:.88rem;font-weight:700;line-height:1.3;margin:0;display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden}" +
    ".vitrina-reco-precio{font-size:1.15rem;font-weight:900;color:#131313;margin:0}" +
    ".vitrina-reco-extra{font-size:.78rem;font-weight:700;color:#1c7a45;margin:0}" +
    ".vitrina-reco-boton{margin-top:auto;align-self:flex-start;background:#c8102e;color:#fff;font-weight:700;font-size:.8rem;padding:.45rem .8rem;border-radius:999px}" +
    ".vitrina-reco-item:hover .vitrina-reco-boton{background:#9a0b23}";
  var estilo = document.createElement("style");
  estilo.textContent = css;
  document.head.appendChild(estilo);

  function esc(s) {
    return String(s || "").replace(/[&<>"]/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c];
    });
  }
  function hoy() {
    var d = new Date();
    return d.getFullYear() + "-" + ("0" + (d.getMonth() + 1)).slice(-2) + "-" + ("0" + d.getDate()).slice(-2);
  }
  function cargar() {
    if (!pedido) {
      pedido = fetch("/recomendados.json", { cache: "no-cache" })
        .then(function (r) { return r.ok ? r.json() : { productos: [] }; })
        .catch(function () { return { productos: [] }; })
        .then(function (d) {
          var h = hoy();
          lista = (d.productos || []).filter(function (p) {
            return p.activo !== false && p.link && p.titulo && (!p.desde || p.desde <= h) && (!p.hasta || p.hasta >= h);
          });
          return lista;
        });
    }
    return pedido;
  }
  function mezclar(a) {
    a = a.slice();
    for (var i = a.length - 1; i > 0; i--) { var j = Math.floor(Math.random() * (i + 1)), t = a[i]; a[i] = a[j]; a[j] = t; }
    return a;
  }
  function tarjeta(p, lugar) {
    return '<a class="vitrina-reco-item" href="' + esc(p.link) + '" target="_blank" rel="noopener sponsored nofollow" ' +
      'data-reco="' + esc(p.id) + '" data-lugar="' + lugar + '">' +
      '<span class="vitrina-reco-foto">' + (p.imagen ? '<img src="' + esc(p.imagen) + '" alt="" loading="lazy">' : "") + "</span>" +
      '<span class="vitrina-reco-cuerpo"><p class="vitrina-reco-nombre">' + esc(p.titulo) + "</p>" +
      (p.precio ? '<p class="vitrina-reco-precio">' + esc(p.precio) + "</p>" : "") +
      (p.extra ? '<p class="vitrina-reco-extra">' + esc(p.extra) + "</p>" : "") +
      '<span class="vitrina-reco-boton">Ver producto</span></span></a>';
  }
  function pintar(el, productos) {
    var cant = parseInt(el.getAttribute("data-cantidad"), 10) || 3;
    var lugar = el.getAttribute("data-lugar") || "nota";
    var elegidos = (cant >= productos.length ? productos : mezclar(productos)).slice(0, cant);
    var atajo = lugar === "servicios" && document.querySelector('a[href="#s-recomendados"]');
    if (atajo) atajo.style.display = elegidos.length ? "" : "none";
    if (!elegidos.length) { el.innerHTML = ""; return; }
    el.innerHTML =
      '<div class="vitrina-reco-cabeza"><p class="vitrina-reco-titulo">' + esc(el.getAttribute("data-titulo") || "Recomendados") + "</p>" +
      '<p class="vitrina-reco-aviso">Enlaces de afiliado: si comprás desde acá, el portal recibe una comisión, sin costo extra para vos.</p></div>' +
      '<div class="vitrina-reco-grilla">' + elegidos.map(function (p) { return tarjeta(p, lugar); }).join("") + "</div>";
  }

  function mostrar() {
    // Debajo de la publicidad de cada nota, un bloque de recomendados (una sola vez por nota).
    var notas = document.querySelectorAll('.vitrina[data-espacio="nota"]');
    for (var i = 0; i < notas.length; i++) {
      var sig = notas[i].nextElementSibling;
      if (sig && sig.classList.contains("vitrina-reco")) continue;
      var caja = document.createElement("div");
      caja.className = "vitrina-reco";
      caja.setAttribute("data-cantidad", "3");
      caja.setAttribute("data-lugar", "nota");
      notas[i].parentNode.insertBefore(caja, notas[i].nextSibling);
    }
    var cajas = document.querySelectorAll(".vitrina-reco:not([data-listo])");
    if (!cajas.length) return;
    cargar().then(function (productos) {
      for (var k = 0; k < cajas.length; k++) {
        cajas[k].setAttribute("data-listo", "1");
        pintar(cajas[k], productos);
      }
    });
  }

  document.addEventListener("click", function (ev) {
    var a = ev.target.closest && ev.target.closest("a[data-reco]");
    if (!a || typeof window.gtag !== "function") return;
    window.gtag("event", "clic_recomendado", { producto: a.getAttribute("data-reco"), ubicacion: a.getAttribute("data-lugar") });
  });

  window.namRecomendados = mostrar;
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", mostrar);
  else mostrar();
})();
