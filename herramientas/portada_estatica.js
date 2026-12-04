#!/usr/bin/env node
/* Escribe en index.html una copia "estática" de la portada (cinta, nota principal, lectura rápida
   y grilla de últimas noticias), armada con los mismos datos de NOTICIAS y LECTURA_RAPIDA.

   ¿Para qué? La portada se arma con JavaScript en el celular del lector. Google, Facebook y
   otros lectores automáticos que no ejecutan JavaScript veían la portada vacía ("No hay noticias
   en esta categoría"). Con esta copia, el contenido ya viene escrito en el HTML; al cargar, el
   script de la portada lo vuelve a dibujar igual que siempre, así que el lector no nota cambios.

   Lo corre herramientas/publicar.py después de cada tanda. Se puede correr a mano:
     node herramientas/portada_estatica.js
   Es idempotente: reemplaza lo que esté entre <!--estatico--> y <!--/estatico-->. */
"use strict";
const fs = require("fs");
const path = require("path");

const INDEX = path.join(__dirname, "..", "index.html");
let html = fs.readFileSync(INDEX, "utf8");

function datos(nombre, cierre) {
  const re = new RegExp("const " + nombre + " = (\\[[\\s\\S]*?\\n    \\])" + cierre);
  const m = html.match(re);
  if (!m) throw new Error("No encontré " + nombre + " en index.html");
  return Function('"use strict"; return (' + m[1] + ");")();
}
const NOTICIAS = datos("NOTICIAS", ";");
const LECTURA_RAPIDA = datos("LECTURA_RAPIDA", "\\s");
const mf = html.match(/const FECHA_NOTA = "([^"]*)"/);
const FECHA_NOTA = mf ? mf[1] : "";

/* Mismo marcado que arman las funciones de la portada (armarCinta, armarHero, armarRapidas, armarGrilla). */
const notaCinta = NOTICIAS.find((n) => n.ultimoMomento) || NOTICIAS[0];
const tramo = '<span class="titular-cinta">' + notaCinta.titular + '</span><span class="sep" aria-hidden="true">●</span>';
const cinta = tramo + tramo;

/* Noticia principal rotativa: misma selección y marcado que heroNotas/heroHTML de index.html. */
const HERO_CANTIDAD = 5;
const heroLista = NOTICIAS.filter((x) => x.destacada).concat(NOTICIAS.filter((x) => !x.destacada)).slice(0, HERO_CANTIDAD);
const esc = (t) => String(t).replace(/"/g, "&quot;");
const hero = '<div class="hero-rotador" id="hero-rotador">' +
  heroLista.map((n, i) =>
    '<button class="hero rot' + (i === 0 ? " activa" : "") + '" type="button" data-nota="' + n.id + '"' + (i ? ' aria-hidden="true" tabindex="-1"' : "") + ' aria-label="Leer la noticia principal: ' + esc(n.titular) + '">' +
      '<span class="foto"><img src="' + n.foto + '" alt="' + esc(n.alt) + '"' + (i ? ' loading="lazy"' : "") + ' /></span>' +
      '<span class="texto">' +
        '<span class="meta-hero"><span class="chip">' + n.categoria + '</span><span class="fecha-hero">' + (n.fecha || FECHA_NOTA) + "</span></span>" +
        "<h2>" + n.titular + "</h2>" +
        '<p class="bajada">' + n.bajada + "</p>" +
        '<span class="leer">Leer la nota completa →</span>' +
      "</span>" +
    "</button>"
  ).join("") +
  "</div>";

const rapidas = LECTURA_RAPIDA.map((r) =>
  '<button class="rapida revelar visible" type="button" data-nota="' + r.nota + '">' +
    "<h3>" + r.titulo + "</h3>" +
    "<p>" + r.texto + "</p>" +
    '<span class="ir">Nota completa →</span>' +
  "</button>"
).join("");

/* Grilla sin repetir lo que ya está arriba (principal rotativa y bloque Alcorta), igual que armarGrilla. */
const arriba = new Set(heroLista.map((n) => n.id));
(html.match(/<!--alcorta-->[\s\S]*?<!--\/alcorta-->/) || [""])[0]
  .replace(/class="alcorta-card" href="\/notas\/([^"]+)"/g, (_, id) => { arriba.add(id); return ""; });
const grilla = NOTICIAS.filter((n) => !arriba.has(n.id)).map((n) =>
  '<button class="tarjeta revelar visible" type="button" data-nota="' + n.id + '">' +
    '<span class="foto"><img src="' + n.foto + '" alt="' + n.alt + '" loading="lazy" />' +
      (n.video ? '<span class="play"><span aria-hidden="true">▶</span></span>' : "") +
    "</span>" +
    '<span class="cuerpo">' +
      '<span class="meta"><span class="chip negro">' + n.categoria + "</span><span>" + (n.fecha || FECHA_NOTA) + "</span></span>" +
      "<h3>" + n.titular + "</h3>" +
      "<p>" + n.bajada + "</p>" +
      '<span class="leer">Leer la nota completa →</span>' +
    "</span>" +
  "</button>"
).join("");

function poner(abre, cierra, contenido) {
  const i = html.indexOf(abre);
  if (i === -1) throw new Error("No encontré " + abre);
  const desde = i + abre.length;
  let hasta;
  if (html.startsWith("<!--estatico-->", desde)) {
    hasta = html.indexOf("<!--/estatico-->", desde) + "<!--/estatico-->".length;
  } else {
    hasta = desde;
  }
  if (!html.startsWith(cierra, hasta)) throw new Error("Marcado inesperado después de " + abre);
  html = html.slice(0, desde) + "<!--estatico-->" + contenido + "<!--/estatico-->" + html.slice(hasta);
}

poner('<div class="movil" id="cinta-movil">', "</div>", cinta);
poner('<div id="hero-slot">', "</div>", hero);
/* La Lectura rápida se quitó de la portada (04/12); si el bloque vuelve, se rellena. */
if (html.includes('id="rapidas"')) poner('<section class="rapidas" id="rapidas" aria-label="Lectura rápida">', "</section>", rapidas);
poner('<section class="grilla" id="grilla" aria-label="Últimas noticias">', "</section>", grilla);
html = html.replace('<p class="sin-resultados" id="sin-resultados">', '<p class="sin-resultados" id="sin-resultados" style="display:none">');

fs.writeFileSync(INDEX, html);
console.log("Portada estática: " + NOTICIAS.length + " notas, " + LECTURA_RAPIDA.length + " de lectura rápida.");
