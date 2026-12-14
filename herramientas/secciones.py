#!/usr/bin/env python3
"""Arma las páginas de secciones, el archivo de notas, "Quiénes somos" y la página de error.

- seccion/<slug>.html: todas las notas de una sección (Alcorta, Región, Policiales, ...).
- archivo.html: todas las notas publicadas, agrupadas por día.
- quienes-somos.html: quiénes somos, cómo trabajamos y contacto (texto en QUIENES_SOMOS).
- 404.html: página para links rotos, con las últimas notas.

Usa el diseño de las notas (la plantilla notas/acrobatas-ice-libertad.html: cabecera, letras,
colores y pie) y los datos de cada página notas/<id>.html, en el orden de sitemap.xml.
Lo llaman publicar.py y fotos_locales.py, así que se actualiza solo con cada tanda.
Uso manual: python3 herramientas/secciones.py
"""
import datetime as dt
import html
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import feeds  # noqa: E402

RAIZ = feeds.RAIZ
SITIO = feeds.SITIO
PLANTILLA = os.path.join(RAIZ, "notas", "acrobatas-ice-libertad.html")
e = html.escape

# Sección de cada categoría (las categorías viejas o sueltas se agrupan en la más parecida).
SECCIONES = [
    ("alcorta", "Alcorta", ["Alcorta"]),
    ("region", "Región", ["Región"]),
    ("policiales", "Policiales", ["Policiales"]),
    ("provincia", "Provincia", ["Provincia", "Santa Fe"]),
    ("nacion", "Nación", ["Nación", "Nacional", "Nacionales", "País", "Política"]),
    ("internacional", "Internacional", ["Internacional"]),
    ("deportes", "Deportes", ["Deportes"]),
    ("cultura", "Cultura", ["Cultura"]),
    ("economia", "Economía", ["Economía"]),
]
DIAS = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre",
         "octubre", "noviembre", "diciembre"]

QUIENES_SOMOS = """
<p><strong>Noticias Alcorta y Zona</strong> es un medio digital de Alcorta, en el sur de la provincia de Santa Fe. Contamos lo que pasa en Alcorta y en los pueblos y ciudades de la zona —Bigand, Máximo Paz, Peyrano, Firmat, Venado Tuerto, Elortondo, Melincué, Carreras y toda la región—, y también las noticias de la provincia y del país que importan a nuestros vecinos.</p>
<p>Publicamos todos los días, en tres tandas: a la mañana, al mediodía y a la noche. Además de la web, estamos en Instagram y en Facebook.</p>
<h2>Cómo trabajamos</h2>
<ul>
<li><strong>Siempre con fuente.</strong> En cada nota decimos de dónde sale la información: un organismo oficial (comunas, municipios, Gobierno de Santa Fe, Fiscalía, policía), un club o institución, o el medio que la publicó primero.</li>
<li><strong>Con palabras propias.</strong> Las notas se redactan de nuevo, sin copiar los textos de otros medios. Las citas textuales van entre comillas.</li>
<li><strong>Fotos reales y con crédito.</strong> Usamos fotos reales del hecho y decimos de quién son. No usamos imágenes inventadas ni ilustraciones para mostrar una noticia.</li>
<li><strong>Cuidado de las personas.</strong> No publicamos datos que permitan identificar a menores de edad ni a víctimas de delitos sexuales.</li>
</ul>
<h2>Correcciones</h2>
<p>Si encontrás un error en una nota, escribinos por WhatsApp. Lo revisamos y, si corresponde, lo corregimos lo antes posible.</p>
<h2>Contacto</h2>
<p>Para enviar una noticia, una foto, una corrección o consultar por publicidad: WhatsApp <a href="https://wa.me/5493465533243">3465 53-3243</a>, Instagram <a href="https://www.instagram.com/noticias.alcorta/">@noticias.alcorta</a> y Facebook <a href="https://www.facebook.com/61577795571598">Noticias Alcorta y Zona</a>.</p>
"""

ESTILO = """
    <style>
      .secciones-nav{ display:flex; flex-wrap:wrap; gap:.45rem; margin:0 0 1.4rem; }
      .secciones-nav a{ border:1px solid var(--linea); background:var(--papel); color:var(--tinta); text-decoration:none; font-weight:700; font-size:.82rem; padding:.38rem .8rem; border-radius:999px; }
      .secciones-nav a:hover, .secciones-nav a.activo{ background:var(--rojo); border-color:var(--rojo); color:#fff; }
      .listado .seguir-grilla{ margin-top:.4rem; }
      .listado .dia{ font-family:"Playfair Display", Georgia, serif; font-size:1.15rem; margin:2rem 0 .6rem; border-top:2px solid var(--negro); padding-top:.8rem; }
      .listado .vacio{ color:var(--gris); }
      .texto-pagina h2{ font-family:"Playfair Display", Georgia, serif; font-size:1.3rem; margin:1.8rem 0 .5rem; }
      .texto-pagina p, .texto-pagina li{ line-height:1.7; }
      .texto-pagina a{ color:var(--rojo); font-weight:700; }
      .articulo.ancho{ max-width:1080px; }
    </style>
"""


def seccion_de(categoria):
    for slug, nombre, cats in SECCIONES:
        if categoria in cats:
            return slug, nombre
    return None, None


def fecha_larga(d):
    return f"{DIAS[d.weekday()]} {d.day} de {MESES[d.month - 1]} de {d.year}"


def src(foto):
    return foto.replace(SITIO, "") if foto.startswith(SITIO) else foto


def tarjeta(n):
    return (
        f'<a class="seguir-card" href="/notas/{n["id"]}"><span class="seguir-foto">'
        f'<img src="{e(src(n["foto"]))}" alt="" loading="lazy" /></span>'
        f'<span class="seguir-cuerpo"><span class="seguir-cat">{e(n["categoria"])}</span>'
        f'<span class="seguir-tit">{e(n["titulo"])}</span></span></a>'
    )


def nav(activo=""):
    enlaces = [("/archivo", "Todas", "archivo")] + [(f"/seccion/{s}", nom, s) for s, nom, _ in SECCIONES]
    return ('<nav class="secciones-nav" aria-label="Secciones">'
            + "".join(f'<a href="{h}"{" class=\"activo\"" if k == activo else ""}>{e(t)}</a>' for h, t, k in enlaces)
            + "</nav>")


def pagina(plantilla, ruta_url, titulo, descripcion, cuerpo, indexar=True):
    t = plantilla
    url = SITIO + ruta_url
    completo = f"{titulo} — Noticias Alcorta y Zona"
    t = re.sub(r"<title>.*?</title>", lambda m: f"<title>{e(completo)}</title>", t, count=1)

    def poner(patron, valor):
        nonlocal t
        t = re.sub(patron, lambda m: m.group(1) + e(valor) + m.group(2), t, count=1)

    poner(r'(<meta name="description" content=")[^"]*(")', descripcion)
    poner(r'(<link rel="canonical" href=")[^"]*(")', url)
    poner(r'(<meta property="og:title" content=")[^"]*(")', completo)
    poner(r'(<meta property="og:description" content=")[^"]*(")', descripcion)
    poner(r'(<meta property="og:url" content=")[^"]*(")', url)
    poner(r'(<meta property="og:image" content=")[^"]*(")', SITIO + "/img/og-portada.jpg")
    poner(r'(<meta name="twitter:title" content=")[^"]*(")', completo)
    poner(r'(<meta name="twitter:description" content=")[^"]*(")', descripcion)
    poner(r'(<meta name="twitter:image" content=")[^"]*(")', SITIO + "/img/og-portada.jpg")
    t = t.replace('<meta property="og:type" content="article" />', '<meta property="og:type" content="website" />', 1)
    t = re.sub(r'\s*<meta property="article:published_time" content="[^"]*" />', "", t, count=1)
    if not indexar:
        t = re.sub(r'<meta name="robots" content="[^"]*" />', '<meta name="robots" content="noindex, follow" />', t, count=1)
        t = re.sub(r'\s*<link rel="canonical" href="[^"]*" />', "", t, count=1)
    ld = ('{\n  "@context": "https://schema.org",\n  "@type": "CollectionPage",\n'
          f'  "name": {feeds_json(completo)},\n  "url": "{url}",\n'
          '  "isPartOf": {"@type": "WebSite", "name": "Noticias Alcorta y Zona", "url": "' + SITIO + '/"}\n}')
    t = re.sub(r'(<script type="application/ld\+json">\n).*?(\n    </script>)',
               lambda m: m.group(1) + ld + m.group(2), t, count=1, flags=re.S)
    t = t.replace("</style>", "</style>" + ESTILO, 1)
    hoy = dt.datetime.now(feeds.AR).date()
    t = re.sub(r'(<span class="lugar">[^<]*</span>\n\s*<span>)[^<]*(</span>)',
               lambda m: m.group(1) + fecha_larga(hoy) + m.group(2), t, count=1)
    articulo = ('<a class="volver" href="/">← Volver a la portada</a>\n'
                f"        <h1>{e(titulo)}</h1>\n        {cuerpo}\n"
                '        <a class="volver" href="/" style="margin-top:2rem">← Volver a la portada</a>\n      ')
    t = re.sub(r'<article class="articulo">\n\s*.*?</article>',
               lambda m: '<article class="articulo ancho listado">\n        ' + articulo + "</article>", t, count=1, flags=re.S)
    # el script del botón "Copiar enlace" es solo de las notas (acá no hay botón)
    t = re.sub(r"\s*<script>\s*function copiarEnlace\(.*?</script>", "", t, count=1, flags=re.S)
    destino = os.path.join(RAIZ, ruta_url.strip("/") + ".html") if ruta_url != "/404" else os.path.join(RAIZ, "404.html")
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    with open(destino, "w", encoding="utf-8") as f:
        f.write(t)


def feeds_json(s):
    import json
    return json.dumps(s, ensure_ascii=False)


def grilla(notas):
    return '<div class="seguir-grilla">' + "".join(tarjeta(n) for n in notas) + "</div>"


ALCORTA_CANTIDAD = 4
DIAS_CORTOS = ["Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom"]
MESES_CORTOS = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]


def es_de_alcorta(n):
    """Notas del pueblo: sección Alcorta o con "alcorta" en la dirección (p. ej. Los Andes de Alcorta)."""
    return n["seccion"] == "alcorta" or "alcorta" in n["id"].split("-")


def sin_alcorta(t):
    """Saca el "Alcorta:" del principio (ya lo dice el título del bloque) y pone mayúscula."""
    t = re.sub(r"^Alcorta:\s*", "", t)
    return t[:1].upper() + t[1:]


def portada_alcorta(notas):
    """Escribe el bloque "Alcorta" de la portada (entre <!--alcorta--> y <!--/alcorta--> de index.html)."""
    ruta = os.path.join(RAIZ, "index.html")
    with open(ruta, encoding="utf-8") as f:
        s = f.read()
    if "<!--alcorta-->" not in s:
        return
    lista = sorted((n for n in notas if es_de_alcorta(n)),
                   key=lambda n: n["fecha"] or dt.datetime.min.replace(tzinfo=feeds.AR), reverse=True)[:ALCORTA_CANTIDAD]
    bloque = ""
    if lista:
        tarjetas = []
        for n in lista:
            d = n["fecha"]
            cuando = f"{DIAS_CORTOS[d.weekday()]} {d.day} {MESES_CORTOS[d.month - 1]}" if d else "Alcorta"
            tarjetas.append(
                f'<a class="alcorta-card" href="/notas/{n["id"]}"><span class="foto">'
                f'<img src="{e(src(n["foto"]))}" alt="" loading="lazy" /></span>'
                f'<span class="cuerpo"><span class="cuando">{cuando}</span>'
                f'<h3>{e(sin_alcorta(n["titulo"]))}</h3></span></a>')
        bloque = (
            '<div class="banda-alcorta"><div class="contenedor">'
            '<div class="seccion-titulo"><span class="marca-roja"></span><h2>Alcorta</h2>'
            '<a class="ver-todas" href="/seccion/alcorta">Ver todas →</a></div>'
            '<p class="lema">Lo que pasa en el pueblo</p>'
            '<div class="alcorta-fila">' + "".join(tarjetas) + "</div></div></div>")
    nuevo = re.sub(r"<!--alcorta-->.*?<!--/alcorta-->", lambda m: "<!--alcorta-->" + bloque + "<!--/alcorta-->",
                   s, count=1, flags=re.S)
    if nuevo != s:
        with open(ruta, "w", encoding="utf-8") as f:
            f.write(nuevo)


def datos_lectores(notas):
    """Escribe /buscar.json (todas las notas, para el buscador) y /horas.json (hora de publicación de las
    notas de los últimos 3 días, para el "Hace 2 h"). Los lee portal.js."""
    import json
    lista = []
    for n in notas:
        f = n["fecha"]
        lista.append({"i": n["id"], "t": n["titulo"], "b": n["bajada"], "c": n["categoria"],
                      "d": f"{f.day} {MESES_CORTOS[f.month - 1]} {f.year}" if f else "",
                      "f": f.isoformat() if f else "", "img": src(n["foto"])})
    limite = dt.datetime.now(feeds.AR) - dt.timedelta(days=3)
    horas = {n["id"]: n["fecha"].isoformat() for n in notas
             if n["fecha"] and "T" in (n.get("publicado") or "") and n["fecha"] >= limite}
    for nombre, datos in (("buscar.json", lista), ("horas.json", horas)):
        with open(os.path.join(RAIZ, nombre), "w", encoding="utf-8") as f:
            json.dump(datos, f, ensure_ascii=False, separators=(",", ":"))


def main():
    with open(PLANTILLA, encoding="utf-8") as f:
        plantilla = f.read()
    notas = feeds.notas_en_orden()
    for n in notas:
        n["seccion"] = seccion_de(n["categoria"])[0]

    for slug, nombre, _ in SECCIONES:
        lista = [n for n in notas if n["seccion"] == slug]
        cuerpo = nav(slug) + (grilla(lista) if lista else '<p class="vacio">Todavía no hay notas en esta sección.</p>')
        pagina(plantilla, f"/seccion/{slug}", nombre,
               f"Todas las noticias de {nombre} en Noticias Alcorta y Zona.", cuerpo)

    partes, dia_actual, grupo = [nav("archivo")], None, []
    import datetime as _dt
    por_dia = sorted(notas, key=lambda n: n["fecha"].date() if n["fecha"] else _dt.date.min, reverse=True)
    for n in por_dia:
        dia = n["fecha"].date() if n["fecha"] else None
        if dia != dia_actual and grupo:
            partes.append(f'<h2 class="dia">{fecha_larga(dia_actual) if dia_actual else "Otras notas"}</h2>' + grilla(grupo))
            grupo = []
        dia_actual = dia
        grupo.append(n)
    if grupo:
        partes.append(f'<h2 class="dia">{fecha_larga(dia_actual) if dia_actual else "Otras notas"}</h2>' + grilla(grupo))
    pagina(plantilla, "/archivo", "Archivo de noticias",
           "Todas las notas publicadas en Noticias Alcorta y Zona, día por día.", "\n        ".join(partes))

    pagina(plantilla, "/quienes-somos", "Quiénes somos",
           "Noticias Alcorta y Zona: medio digital de Alcorta, Santa Fe. Cómo trabajamos, correcciones y contacto.",
           '<div class="texto-nota texto-pagina">' + QUIENES_SOMOS + "</div>")

    pagina(plantilla, "/404", "No encontramos esta página",
           "La página que buscás no existe o cambió de dirección.",
           '<p class="bajada">La página que buscás no existe o cambió de dirección. Estas son las últimas noticias:</p>'
           + grilla(notas[:6]) + nav(), indexar=False)
    pagina(plantilla, "/buscar", "Buscar noticias",
           "Buscá entre todas las notas de Noticias Alcorta y Zona.",
           '<div id="buscador"><p>Cargando el buscador…</p></div>', indexar=False)
    pagina(plantilla, "/para-el-canal", "Para el canal de WhatsApp",
           "Notas del día listas para copiar al canal de WhatsApp.",
           '<div id="para-canal"><p>Cargando…</p></div>', indexar=False)
    pagina(plantilla, "/recomendados", "Recomendados",
           "Productos recomendados por Noticias Alcorta y Zona (enlaces de afiliado de Mercado Libre).",
           '<p class="bajada">Los productos de la placa semanal y algunos más. Son enlaces de afiliado: '
           'si comprás desde acá, el portal recibe una comisión, sin costo extra para vos.</p>'
           '<div class="vitrina-reco" data-cantidad="60" data-lugar="recomendados" '
           'data-titulo="Recomendados de la semana"></div>')
    datos_lectores(notas)
    portada_alcorta(notas)
    import versiones  # números de versión de scripts y estilos (después de escribir todas las páginas)
    versiones.main()
    print(f"Secciones: {len(SECCIONES)} páginas, archivo con {len(notas)} notas, quiénes somos y 404.")


if __name__ == "__main__":
    main()
