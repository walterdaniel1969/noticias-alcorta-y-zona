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

Es seguro correrlo varias veces: si las líneas ya están, no hace nada.
Uso: python3 herramientas/mejoras_paginas.py
"""
import glob
import os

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
VER_TODAS = ('<p style="text-align:center;margin:1.6rem 0 0"><a href="/archivo" style="display:inline-block;'
             'font-weight:800;color:var(--rojo);text-decoration:none;border:2px solid var(--rojo);border-radius:999px;'
             'padding:.6rem 1.3rem">Ver todas las notas →</a></p>')


def main():
    rutas = [os.path.join(RAIZ, "index.html")] + glob.glob(os.path.join(RAIZ, "notas", "*.html"))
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
        if t == antes:
            continue
        with open(ruta, "w", encoding="utf-8") as f:
            f.write(t)
        cambiadas += 1
    print(f"Páginas actualizadas: {cambiadas} de {len(rutas)}")


if __name__ == "__main__":
    main()
