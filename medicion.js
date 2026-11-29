/* Medición de Noticias Alcorta y Zona (Google Analytics 4, G-2S0JB490XG).
   Se carga en la portada y en todas las notas, después del gtag.

   Eventos que envía:
   - leer_nota         una nota abierta dentro de la portada (nota_id, nota_titulo, nota_categoria)
   - lectura_completa  llegó al 75 % de la nota y estuvo al menos 20 segundos (nota_id)
   - clic_whatsapp     tocó el WhatsApp de contacto
   - compartir         compartió una nota (method: whatsapp / facebook / x / copiar)
   - clic_anuncio      tocó un anuncio: cualquier elemento con data-anunciante="Nombre"
                       (y opcional data-ubicacion="portada" / "nota" / "lateral")

   Tráfico interno: abrir el sitio una vez con ?no_medir=1 deja de medir ese navegador;
   ?medir=1 lo vuelve a medir. (El bloqueo en sí está en el <head>, antes del gtag config.) */
(function () {
  if (typeof window.gtag !== "function") return;
  var gtag = window.gtag;

  function evento(nombre, datos) {
    try { gtag("event", nombre, datos || {}); } catch (e) {}
  }

  /* ---------- Lectura completa ---------- */
  var lectura = null; // { id, desde, enviada }

  function empezarLectura(id) {
    lectura = { id: id, desde: Date.now(), enviada: false };
  }

  function revisarLectura() {
    if (!lectura || lectura.enviada) return;
    var alto = document.documentElement.scrollHeight - window.innerHeight;
    if (alto <= 0) return;
    var avance = window.scrollY / alto;
    if (avance >= 0.75 && Date.now() - lectura.desde >= 20000) {
      lectura.enviada = true;
      evento("lectura_completa", { nota_id: lectura.id });
    }
  }
  window.addEventListener("scroll", revisarLectura, { passive: true });

  /* Página propia de una nota: /notas/<id> */
  var m = location.pathname.match(/\/notas\/([^\/.]+)/);
  if (m) empezarLectura(m[1]);

  /* Nota abierta dentro de la portada (la llama index.html) */
  window.namLeerNota = function (n) {
    if (!n) return;
    evento("leer_nota", {
      nota_id: n.id,
      nota_titulo: String(n.titular || "").slice(0, 100),
      nota_categoria: n.categoria || ""
    });
    empezarLectura(n.id);
  };
  window.namCerrarNota = function () { lectura = null; };

  /* Portada abierta directo en una nota (#nota-<id>), antes de que cargara este script */
  var h = location.hash.match(/^#nota-(.+)/);
  var abierta = document.querySelector("#vista-articulo.abierta h1");
  if (h && abierta) {
    window.namLeerNota({ id: decodeURIComponent(h[1]), titular: abierta.textContent, categoria: "" });
  }

  /* ---------- Clics ---------- */
  document.addEventListener("click", function (e) {
    var t = e.target;
    if (!t || !t.closest) return;

    var anuncio = t.closest("[data-anunciante]");
    if (anuncio) {
      evento("clic_anuncio", {
        anunciante: anuncio.getAttribute("data-anunciante"),
        ubicacion: anuncio.getAttribute("data-ubicacion") || (m ? "nota" : "portada")
      });
    }

    if (t.closest("#btn-copiar-enlace, .compartir-copiar")) {
      evento("compartir", { method: "copiar" });
      return;
    }

    var a = t.closest("a[href]");
    if (!a) return;
    var href = a.href || "";
    if (/wa\.me\/\?text=|api\.whatsapp\.com\/send\?text=/.test(href)) {
      evento("compartir", { method: "whatsapp" });
    } else if (/facebook\.com\/sharer/.test(href)) {
      evento("compartir", { method: "facebook" });
    } else if (/(twitter|x)\.com\/intent/.test(href)) {
      evento("compartir", { method: "x" });
    } else if (/wa\.me\/\d|api\.whatsapp\.com\/send\?phone=/.test(href)) {
      evento("clic_whatsapp", { ubicacion: m ? "nota" : "portada" });
    }
  }, true);
})();
