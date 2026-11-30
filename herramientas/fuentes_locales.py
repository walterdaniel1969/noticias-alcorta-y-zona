#!/usr/bin/env python3
"""Guarda en el portal las tipografías de la portada (Playfair Display y Plus Jakarta Sans).

Hoy la portada las baja de Google Fonts en cada visita (dos conexiones extra a otros servidores).
Este script baja una sola vez los archivos .woff2 (solo los alfabetos latino y latino extendido,
que alcanzan para el castellano), los guarda en fuentes/ con su hoja fuentes/fuentes.css, y cambia
en index.html el enlace a Google Fonts por /fuentes/fuentes.css. El diseño queda igual.

Lo corre GitHub Actions (.github/workflows/fuentes.yml), porque necesita internet.
Si algo falla, no toca index.html.
"""
import os
import re
import sys
import urllib.request

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DESTINO = os.path.join(RAIZ, "fuentes")
INDEX = os.path.join(RAIZ, "index.html")
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/124.0 Safari/537.36")
SUBSETS = ("latin", "latin-ext")


def bajar(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=40) as r:
        return r.read()


def main():
    with open(INDEX, encoding="utf-8") as f:
        txt = f.read()
    m = re.search(r'\s*<link rel="preconnect" href="https://fonts.googleapis.com" />'
                  r'\s*<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />'
                  r'\s*<link href="(https://fonts.googleapis.com/css2\?[^"]+)" rel="stylesheet" />', txt)
    if not m:
        print("index.html ya no usa Google Fonts (o cambió el formato): no hago nada.")
        return
    css_url = m.group(1).replace("&amp;", "&")
    css = bajar(css_url).decode("utf-8")
    bloques = re.findall(r"/\* ([a-z-]+) \*/\s*(@font-face\s*\{[^}]*\})", css)
    if not bloques:
        sys.exit("No encontré @font-face en la respuesta de Google Fonts")
    os.makedirs(DESTINO, exist_ok=True)
    salida, bajados = [], {}
    for subset, bloque in bloques:
        if subset not in SUBSETS:
            continue
        fam = re.search(r"font-family: '([^']+)'", bloque).group(1)
        url = re.search(r"src: url\(([^)]+)\)", bloque).group(1)
        if url not in bajados:
            nombre = f"{fam.lower().replace(' ', '-')}-{subset}-{len(bajados) + 1}.woff2"
            with open(os.path.join(DESTINO, nombre), "wb") as f:
                f.write(bajar(url))
            bajados[url] = nombre
        salida.append(f"/* {subset} */\n" + bloque.replace(url, "/fuentes/" + bajados[url]))
    with open(os.path.join(DESTINO, "fuentes.css"), "w", encoding="utf-8") as f:
        f.write("/* Tipografías del portal, guardadas localmente (herramientas/fuentes_locales.py) */\n"
                + "\n".join(salida) + "\n")
    txt = txt.replace(m.group(0), '\n    <link rel="stylesheet" href="/fuentes/fuentes.css" />', 1)
    with open(INDEX, "w", encoding="utf-8") as f:
        f.write(txt)
    print(f"Listo: {len(bajados)} archivos de fuentes en fuentes/, index.html actualizado.")


if __name__ == "__main__":
    main()
