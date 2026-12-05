#!/usr/bin/env python3
"""Agrega a la portada y a todas las notas (incluida la plantilla) dos líneas en el <head>:

- <meta name="robots" ... max-image-preview:large>: permiso para que Google muestre la foto en
  grande en Discover y en los resultados (más clics).
- <meta name="text-scale" content="scale">: el texto sigue el tamaño de letra elegido en el celular
  (también en la app instalada).
- <link rel="alternate" type="application/rss+xml">: avisa que el portal tiene feed RSS (feed.xml).
- En las notas, <link rel="stylesheet" href="/fuentes/fuentes.css">: las mismas letras de la portada
  (Playfair Display y Plus Jakarta Sans), guardadas en el propio portal.
- En el pie de todas las páginas, los enlaces a las secciones, el archivo y "Quiénes somos";
  y en la portada, debajo de las últimas noticias, el enlace "Ver todas las notas".
- Arriba de todas las páginas (debajo del logo), el menú de secciones; y en el celular, el encabezado
  compacto para que la primera noticia se vea sin bajar (estilos en <style id="ajustes-portal">).
- En el pie de todas las páginas, el TikTok del portal (@noticias.alcorta).
- En todas las páginas, <script src="/portal.js">: clima, "Hace 2 h", buscador, lo más leído y "Sumate".
- En las notas, saca del final del texto la cola pensada para Instagram (fecha suelta,
  "Nota completa y audio en ... (link en bio)" y hashtags). publicar.py ya no la pone en la web.

Es seguro correrlo varias veces: si las líneas ya están, no hace nada.
Uso: python3 herramientas/mejoras_paginas.py
"""
import glob
import os
import re

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VIEWPORT = '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover" />'
LINEAS = [
    '<meta name="text-scale" content="scale" />',
    '<meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1" />',
    '<link rel="alternate" type="application/rss+xml" title="Noticias Alcorta y Zona" href="https://noticiasalcortayzona.com/feed.xml" />',
]

FUENTES = '<link rel="stylesheet" href="/fuentes/fuentes.css" />'
_A = 'style="color:#eceae6;text-decoration:none"'
PIE = ('<nav class="pie-secciones" aria-label="Secciones" style="display:flex;flex-wrap:wrap;gap:.45rem 1.1rem;'
       'margin-top:1.6rem;font-size:.88rem;font-weight:700">'
       + "".join(f'<a href="{h}" {_A}>{t}</a>' for h, t in [
           ("/seccion/alcorta", "Alcorta"), ("/seccion/region", "Región"), ("/seccion/policiales", "Policiales"),
           ("/seccion/provincia", "Provincia"), ("/seccion/nacion", "Nación"), ("/seccion/internacional", "Internacional"),
           ("/seccion/deportes", "Deportes"), ("/seccion/cultura", "Cultura"), ("/seccion/economia", "Economía"),
           ("/archivo", "Archivo"), ("/quienes-somos", "Quiénes somos")])
       + "</nav>")

# Menú de secciones arriba (debajo del logo), en todas las páginas. En el celular se desliza de costado.
MENU = ('<nav class="menu-secciones" aria-label="Secciones del portal"><div class="contenedor">'
        + "".join(f'<a href="{h}">{t}</a>' for h, t in [
            ("/", "Inicio"), ("/buscar", "🔍 Buscar"), ("/seccion/alcorta", "Alcorta"), ("/seccion/region", "Región"),
            ("/seccion/policiales", "Policiales"), ("/seccion/provincia", "Provincia"), ("/seccion/nacion", "Nación"),
            ("/seccion/internacional", "Internacional"), ("/seccion/deportes", "Deportes"),
            ("/seccion/economia", "Economía"), ("/seccion/cultura", "Cultura"), ("/quinielas", "Quinielas"),
            ("/archivo", "Archivo")])
        + "</div></nav>"
        '<script>(function(){var p=location.pathname.replace(/\\.html$/,"").replace(/\\/$/,"")||"/";'
        'document.querySelectorAll(".menu-secciones a").forEach(function(a){'
        'if(a.getAttribute("href")===p)a.setAttribute("aria-current","page")})})()</script>\n    ')

# Estilos del menú y encabezado compacto en el celular (la primera noticia se ve sin bajar).
AJUSTES_CSS = """<style id="ajustes-portal">
      body{ overflow-x:clip; }
      .menu-secciones{ background:#fff; border-bottom:1px solid #e4e1da; }
      .menu-secciones .contenedor{ display:flex; gap:0 1.2rem; overflow-x:auto; white-space:nowrap;
        justify-content:safe center; scrollbar-width:none; -webkit-overflow-scrolling:touch; }
      .menu-secciones .contenedor::-webkit-scrollbar{ display:none; }
      .menu-secciones a{ flex:none; color:#1e1e20; text-decoration:none; font:700 .86rem 'Plus Jakarta Sans',system-ui,sans-serif;
        padding:.8rem 0 .65rem; border-bottom:3px solid transparent; }
      .menu-secciones a:hover, .menu-secciones a[aria-current]{ color:#c8102e; border-bottom-color:#c8102e; }
      @media (max-width:600px){
        .menu-secciones .contenedor{ justify-content:flex-start; gap:0 1.05rem;
          -webkit-mask-image:linear-gradient(90deg,#000 85%,transparent); mask-image:linear-gradient(90deg,#000 85%,transparent); }
        .menu-secciones a{ font-size:.84rem; padding:.75rem 0 .6rem; }
        .barra-fecha .contenedor > span:first-child:not(#fecha-hoy){ display:none; }
        .barra-fecha .contenedor > span{ white-space:nowrap; }
        .barra-fecha{ letter-spacing:.04em; }
        .barra-fecha .contenedor{ flex-wrap:wrap; column-gap:.8rem; row-gap:0; }
        .portada img{ max-height:50vw; object-position:center 36%; }
        .nota-cabecera .contenedor{ padding:.45rem 0; }
        .nota-cabecera img{ max-height:64px; }
        .banda-instagram{ padding:.55rem 0; }
        .banda-instagram .contenedor{ flex-wrap:wrap; justify-content:center; gap:.45rem .5rem; }
        .banda-instagram .btn-instagram{ font-size:.8rem; padding:.5rem 1rem; box-shadow:none; }
        .banda-instagram .nam-app-acceso-envoltura, .banda-instagram .nam-avisos-envoltura{ flex:0 0 auto !important; width:auto !important; }
        .nam-app-acceso, .nam-avisos-acceso{ margin:0 !important; font-size:.76rem !important; }
        .nam-app-acceso{ padding:.42rem .2rem !important; }
        .nam-avisos-acceso{ padding:.42rem .85rem !important; }
        .nam-largo{ display:none; }
      }
    </style>"""

# Cola pensada para Instagram al final del texto de las notas: fecha suelta,
# "Nota completa y audio en ... (link en bio)" y hashtags. En la web no va.
COLA_REDES = re.compile(
    r"(?:#.*|.*\(link en bio\).*|(?:Este\s+)?(?:lunes|martes|miércoles|jueves|viernes|sábado|domingo)\s+\d{1,2}\s+de\s+\w+\s+de\s+\d{4}\.?)",
    re.I | re.S,
)


def sin_cola_redes(t):
    m = re.search(r'(<div class="texto-nota">)(.*?)(</div>)', t, re.S)
    if not m:
        return t
    ps = re.findall(r"<p>(.*?)</p>", m.group(2), re.S)
    if "".join(f"<p>{p}</p>" for p in ps) != m.group(2):
        return t  # el texto tiene algo más que párrafos simples: no se toca
    n = len(ps)
    while n > 1 and COLA_REDES.fullmatch(ps[n - 1].strip()):
        n -= 1
    if n == len(ps):
        return t
    nuevo = "".join(f"<p>{p}</p>" for p in ps[:n])
    return t[:m.start(2)] + nuevo + t[m.end(2):]


# TikTok del portal en el pie, junto a WhatsApp, Instagram y Facebook.
TIKTOK = "https://www.tiktok.com/@noticias.alcorta"
TIKTOK_SVG = ('<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M19.59 6.69a4.83 4.83 0 0 1-3.77-4.25V2h-3.45v13.67'
              'a2.89 2.89 0 0 1-5.2 1.74 2.89 2.89 0 0 1 2.31-4.64 2.93 2.93 0 0 1 .88.13V9.4a6.84 6.84 0 0 0-1-.05'
              'A6.33 6.33 0 0 0 5 20.1a6.34 6.34 0 0 0 10.86-4.43v-7a8.16 8.16 0 0 0 4.77 1.52v-3.4a4.85 4.85 0 0 1-1-.1z"/></svg>')


def con_tiktok(t):
    if TIKTOK in t:
        return t
    m = re.search(r'<a class="contacto" href="https://www\.facebook\.com/61577795571598"[^>]*>(.*?)</a>', t, re.S)
    if not m:
        return t
    con_icono = "<svg" in m.group(1)
    enlace = (f'<a class="contacto" href="{TIKTOK}" target="_blank" rel="noopener">'
              + ("\n            " + TIKTOK_SVG + "\n            @noticias.alcorta\n          " if con_icono else "TikTok @noticias.alcorta")
              + "</a>")
    sep = "\n          " if con_icono else ""
    return t[:m.end()] + sep + enlace + t[m.end():]


VER_TODAS = ('<p style="text-align:center;margin:1.6rem 0 0"><a href="/archivo" style="display:inline-block;'
             'font-weight:800;color:var(--rojo);text-decoration:none;border:2px solid var(--rojo);border-radius:999px;'
             'padding:.6rem 1.3rem">Ver todas las notas →</a></p>')


def main():
    rutas = ([os.path.join(RAIZ, "index.html")] + glob.glob(os.path.join(RAIZ, "notas", "*.html"))
             + [p for p in glob.glob(os.path.join(RAIZ, "*.html")) if not p.endswith("index.html")]
             + glob.glob(os.path.join(RAIZ, "seccion", "*.html")))
    cambiadas = 0
    for ruta in rutas:
        with open(ruta, encoding="utf-8") as f:
            t = f.read()
        faltan = [l for l in LINEAS if l.split(" content=")[0].split(" title=")[0] not in t]
        if "/notas/" in ruta.replace(os.sep, "/") and "/fuentes/fuentes.css" not in t:
            faltan.append(FUENTES)
        antes = t
        if faltan and VIEWPORT in t:
            t = t.replace(VIEWPORT, VIEWPORT + "".join("\n    " + l for l in faltan), 1)
        if "pie-secciones" not in t and '<div class="cierre">' in t:
            t = t.replace('<div class="cierre">', PIE + '<div class="cierre">', 1)
        marca = '<p class="sin-resultados" id="sin-resultados" style="display:none">No hay noticias en esta categoría por el momento.</p>'
        if ruta.endswith("index.html") and "Ver todas las notas" not in t and marca in t:
            t = t.replace(marca, marca + "\n        " + VER_TODAS, 1)
        if '<div class="banda-instagram">' in t:
            if 'id="ajustes-portal"' in t:
                t = re.sub(r'<style id="ajustes-portal">.*?</style>', lambda _: AJUSTES_CSS, t, count=1, flags=re.S)
            elif "</head>" in t:
                t = t.replace("</head>", "  " + AJUSTES_CSS + "\n  </head>", 1)
            if 'class="menu-secciones"' not in t:
                t = t.replace('<div class="banda-instagram">', MENU + '<div class="banda-instagram">', 1)
            else:
                t = re.sub(r'<nav class="menu-secciones".*?</script>\n    ', lambda _: MENU, t, count=1, flags=re.S)
        if 'src="/portal.js' not in t and re.search(r'<script src="/app\.js[^"]*" defer></script>', t):
            t = re.sub(r'(<script src="/app\.js[^"]*" defer></script>)', lambda m: m.group(1) + '\n    <script src="/portal.js" defer></script>', t, count=1)
        if "/notas/" in ruta.replace(os.sep, "/"):
            t = sin_cola_redes(t)
        t = con_tiktok(t)
        if t == antes:
            continue
        with open(ruta, "w", encoding="utf-8") as f:
            f.write(t)
        cambiadas += 1
    print(f"Páginas actualizadas: {cambiadas} de {len(rutas)}")


if __name__ == "__main__":
    main()
