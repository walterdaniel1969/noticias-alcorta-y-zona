/* Espacios de publicidad de Noticias Alcorta y Zona.

   Espacios del sitio:
   - "portada-1"  en la portada, debajo de la noticia principal
   - "portada-2"  en la portada, antes de "Últimas noticias"
   - "nota"       al final de cada nota (en su página y abierta desde la portada)

   Para cargar un anuncio, agregá un objeto a ANUNCIOS:
     {
       anunciante: "Nombre del comercio",      // así aparece en Analytics
       espacio: "portada-1",                    // o "portada-2", "nota", o ["portada-1", "nota"]
       imagen: "/img/anuncios/comercio.jpg",    // horizontal, 1200 × 300 px
       imagenMovil: "/img/anuncios/comercio-movil.jpg", // opcional, 800 × 500 px
       html: "/anuncios/comercio.html",         // en vez de imagen: anuncio animado en HTML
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
    anunciante: "NODO Fibra (ejemplo)",
    espacio: "portada-1",
    html: "/anuncios/nodo-fibra.html",
    link: "tel:3414872915",
    demo: true
  }
];

(function () {
  var WHATSAPP = "5493465533243";
  var MENSAJE = "Hola! Quiero información para anunciar en Noticias Alcorta y Zona.";

  var css =
    ".espacio-pub{margin:1.6rem 0;font-family:'Plus Jakarta Sans',system-ui,-apple-system,'Segoe UI',sans-serif}" +
    ".espacio-pub:empty{display:none}" +
    ".pub-etiqueta{display:block;font-size:.66rem;letter-spacing:.14em;text-transform:uppercase;color:#8a877f;margin:0 0 .4rem}" +
    ".pub-anuncio{display:block;border-radius:8px;overflow:hidden;border:1px solid #e4e1da;background:#fff;line-height:0}" +
    ".pub-anuncio img{display:block;width:100%;height:auto}" +
    ".pub-html{aspect-ratio:4/1}.pub-html iframe{display:block;width:100%;height:100%;border:0}" +
    "@media (max-width:600px){.pub-html{aspect-ratio:8/5}}" +
    ".pub-libre{display:flex;align-items:center;justify-content:space-between;gap:1.2rem;flex-wrap:wrap;" +
      "text-decoration:none;color:#1e1e20;background:#fff;border:1px solid #e4e1da;border-left:5px solid #c8102e;" +
      "border-radius:8px;padding:1.15rem 1.3rem;transition:box-shadow .2s}" +
    ".pub-libre:hover{box-shadow:0 14px 34px rgba(19,19,19,.09)}" +
    ".pub-libre-titulo{font-family:'Playfair Display',Georgia,serif;font-weight:800;font-size:1.45rem;line-height:1.15;margin:0 0 .25rem;color:#131313}" +
    ".pub-libre-texto{margin:0;font-size:.93rem;line-height:1.45;color:#5b5b5e;max-width:46ch}" +
    ".pub-libre-boton{flex:none;display:inline-flex;align-items:center;gap:.45rem;background:#c8102e;color:#fff;" +
      "font-weight:700;font-size:.9rem;padding:.7rem 1.1rem;border-radius:999px;white-space:nowrap}" +
    ".pub-libre:hover .pub-libre-boton{background:#9a0b23}" +
    "@media (max-width:560px){.pub-libre{padding:1rem 1.05rem}.pub-libre-titulo{font-size:1.25rem}.pub-libre-boton{width:100%;justify-content:center}}";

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
        return '<span class="pub-etiqueta">Publicidad</span>' +
          '<div class="pub-anuncio pub-html" data-anunciante="' + esc(a.anunciante) + '" data-ubicacion="' + espacio + '">' +
          '<iframe src="' + esc(a.html) + '" title="Publicidad: ' + esc(a.anunciante) + '" loading="lazy" scrolling="no"></iframe></div>';
      }
      var img = a.imagenMovil
        ? '<picture><source media="(max-width:600px)" srcset="' + esc(a.imagenMovil) + '"><img src="' + esc(a.imagen) + '" alt="' + esc(a.anunciante) + '" loading="lazy"></picture>'
        : '<img src="' + esc(a.imagen) + '" alt="' + esc(a.anunciante) + '" loading="lazy">';
      return '<span class="pub-etiqueta">Publicidad</span>' +
        '<a class="pub-anuncio" href="' + esc(a.link || "#") + '" target="_blank" rel="noopener sponsored" ' +
        'data-anunciante="' + esc(a.anunciante) + '" data-ubicacion="' + espacio + '">' + img + "</a>";
    }
    return '<span class="pub-etiqueta">Publicidad</span>' +
      '<a class="pub-libre" href="https://wa.me/' + WHATSAPP + "?text=" + encodeURIComponent(MENSAJE) + '" target="_blank" rel="noopener" ' +
      'data-anunciante="Espacio libre" data-ubicacion="' + espacio + '">' +
        "<span><p class=\"pub-libre-titulo\">Tu comercio, acá.</p>" +
        '<p class="pub-libre-texto">Llegá todos los días a los vecinos de Alcorta y la zona. Anunciá en el portal y en nuestras redes.</p></span>' +
        '<span class="pub-libre-boton">Consultar por WhatsApp</span>' +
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
    var espacios = document.querySelectorAll(".espacio-pub[data-espacio]:not([data-listo])");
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
    var marcos = document.querySelectorAll(".pub-html iframe");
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

  window.namAnuncios = mostrar;
  mostrar();
})();
