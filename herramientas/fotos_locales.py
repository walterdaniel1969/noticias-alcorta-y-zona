#!/usr/bin/env python3
"""Guarda en el portal una copia de las fotos que las notas toman de otros sitios.

Hoy cada nota muestra la foto directo desde el sitio de origen (gobierno, municipio, medio).
Si ese sitio cambia el enlace, se cae o bloquea el acceso, la nota queda sin imagen. Este
script baja cada foto externa, la achica (máx. 1200 px de ancho, JPG optimizado) y la guarda
en img/notas/<id>.jpg; después cambia las referencias en index.html y en notas/*.html.

Lo corre GitHub Actions (.github/workflows/fotos.yml) cada vez que cambia index.html.
Si una foto no se puede bajar, la nota queda como estaba (se reintenta en la próxima corrida).
Uso manual: python3 herramientas/fotos_locales.py
"""
import glob
import html
import io
import json
import os
import re
import sys
import urllib.request

from PIL import Image

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDEX = os.path.join(RAIZ, "index.html")
DESTINO = os.path.join(RAIZ, "img", "notas")
SITIO = "https://noticiasalcortayzona.com"
ANCHO_MAX = 1200


def externas():
    """[(id, url)] de las fotos externas de NOTICIAS en index.html y de las páginas de notas."""
    with open(INDEX, encoding="utf-8") as f:
        txt = f.read()
    ini = txt.index("const NOTICIAS = [")
    fin = txt.index("\n    ];", ini)
    bloque = txt[ini:fin]
    res = {}
    actual = None
    for linea in bloque.splitlines():
        m = re.match(r'\s*id: ("(?:[^"\\]|\\.)*")', linea)
        if m:
            actual = json.loads(m.group(1))
        m = re.match(r'\s*foto: ("(?:[^"\\]|\\.)*")', linea)
        if m and actual:
            url = json.loads(m.group(1))
            if url.startswith("http") and SITIO not in url:
                res[actual] = url
    # notas que ya salieron de la portada pero cuya página usa una foto externa
    for ruta in glob.glob(os.path.join(RAIZ, "notas", "*.html")):
        nid = os.path.splitext(os.path.basename(ruta))[0]
        if nid in res:
            continue
        with open(ruta, encoding="utf-8") as f:
            pagina = f.read()
        m = re.search(r'<meta property="og:image" content="([^"]+)"', pagina)
        if m:
            url = html.unescape(m.group(1))
            if url.startswith("http") and SITIO not in url:
                res[nid] = url
    return sorted(res.items())


def bajar(url):
    req = urllib.request.Request(url, headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
                      "Chrome/124.0 Safari/537.36",
        "Accept": "image/avif,image/webp,image/jpeg,image/png,image/*;q=0.8",
    })
    with urllib.request.urlopen(req, timeout=40) as r:
        datos = r.read()
    im = Image.open(io.BytesIO(datos))
    im.load()
    if im.width < 300:
        raise ValueError(f"foto muy chica ({im.width}px)")
    return im


def guardar(nid, im):
    os.makedirs(DESTINO, exist_ok=True)
    im = im.convert("RGB")
    if im.width > ANCHO_MAX:
        im = im.resize((ANCHO_MAX, round(im.height * ANCHO_MAX / im.width)), Image.LANCZOS)
    ruta = os.path.join(DESTINO, nid + ".jpg")
    im.save(ruta, quality=82, optimize=True, progressive=True)
    return "img/notas/" + nid + ".jpg"


def reemplazar(url, local):
    """Cambia la URL externa por la copia local en la portada y en todas las páginas de notas."""
    formas = {url, html.escape(url, quote=True), url.replace("&", "&amp;")}
    with open(INDEX, encoding="utf-8") as f:
        txt = f.read()
    nuevo = txt
    for forma in formas:
        nuevo = nuevo.replace(forma, local)
    if nuevo != txt:
        with open(INDEX, "w", encoding="utf-8") as f:
            f.write(nuevo)
    absoluta = SITIO + "/" + local
    for ruta in glob.glob(os.path.join(RAIZ, "notas", "*.html")):
        with open(ruta, encoding="utf-8") as f:
            pagina = f.read()
        nueva = pagina
        for forma in formas:
            nueva = nueva.replace(forma, absoluta)
        if nueva != pagina:
            with open(ruta, "w", encoding="utf-8") as f:
                f.write(nueva)


def main():
    lista = externas()
    print(f"Fotos externas: {len(lista)}")
    ok = 0
    for nid, url in lista:
        try:
            local = guardar(nid, bajar(url))
            reemplazar(url, local)
            ok += 1
            print("OK   ", nid, "<-", url[:90])
        except Exception as e:
            print("FALLÓ", nid, "<-", url[:90], "|", str(e)[:120], file=sys.stderr)
    print(f"Listo: {ok} guardadas, {len(lista) - ok} quedan externas.")


if __name__ == "__main__":
    main()
