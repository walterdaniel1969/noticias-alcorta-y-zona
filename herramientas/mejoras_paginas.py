#!/usr/bin/env python3
"""Agrega a la portada y a todas las notas (incluida la plantilla) dos líneas en el <head>:

- <meta name="robots" ... max-image-preview:large>: permiso para que Google muestre la foto en
  grande en Discover y en los resultados (más clics).
- <link rel="alternate" type="application/rss+xml">: avisa que el portal tiene feed RSS (feed.xml).
- En las notas, <link rel="stylesheet" href="/fuentes/fuentes.css">: las mismas letras de la portada
  (Playfair Display y Plus Jakarta Sans), guardadas en el propio portal.

Es seguro correrlo varias veces: si las líneas ya están, no hace nada.
Uso: python3 herramientas/mejoras_paginas.py
"""
import glob
import os

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VIEWPORT = '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover" />'
LINEAS = [
    '<meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1" />',
    '<link rel="alternate" type="application/rss+xml" title="Noticias Alcorta y Zona" href="https://noticiasalcortayzona.com/feed.xml" />',
]

FUENTES = '<link rel="stylesheet" href="/fuentes/fuentes.css" />'


def main():
    rutas = [os.path.join(RAIZ, "index.html")] + glob.glob(os.path.join(RAIZ, "notas", "*.html"))
    cambiadas = 0
    for ruta in rutas:
        with open(ruta, encoding="utf-8") as f:
            t = f.read()
        faltan = [l for l in LINEAS if l.split(" content=")[0].split(" title=")[0] not in t]
        if "/notas/" in ruta.replace(os.sep, "/") and "/fuentes/fuentes.css" not in t:
            faltan.append(FUENTES)
        if not faltan or VIEWPORT not in t:
            continue
        t = t.replace(VIEWPORT, VIEWPORT + "".join("\n    " + l for l in faltan), 1)
        with open(ruta, "w", encoding="utf-8") as f:
            f.write(t)
        cambiadas += 1
    print(f"Páginas actualizadas: {cambiadas} de {len(rutas)}")


if __name__ == "__main__":
    main()
