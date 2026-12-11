#!/usr/bin/env python3
"""Guarda en el portal una copia de las fotos que las notas toman de otros sitios.

Hoy cada nota muestra la foto directo desde el sitio de origen (gobierno, municipio, medio).
Si ese sitio cambia el enlace, se cae o bloquea el acceso, la nota queda sin imagen. Este
script baja cada foto externa, la achica (máx. 1200 px de ancho, JPG optimizado) y la guarda
en img/notas/<id>.jpg; después cambia las referencias en index.html y en notas/*.html.

Lo corre GitHub Actions (.github/workflows/fotos.yml) cada vez que cambia index.html.
Si una foto no se puede bajar, la nota queda como estaba (se reintenta en la próxima corrida).
Además, para que las notas carguen más rápido: de cada foto local hace una copia WebP
(img/notas/<id>.webp, más liviana) y en la página de la nota la muestra con <picture> (WebP con
el JPG de respaldo), con ancho y alto fijos para que la página no "salte" mientras carga.
El JPG queda igual (lo usan las vistas previas, las placas y Metricool).
Uso manual: python3 herramientas/fotos_locales.py
"""
import glob
import html
import io
import json
import os
import re
import sys
import time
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
    limite = time.time() + 25  # ninguna descarga puede tardar más de 25 s en total
    partes = []
    with urllib.request.urlopen(req, timeout=15) as r:
        while True:
            trozo = r.read(65536)
            if not trozo:
                break
            partes.append(trozo)
            if time.time() > limite:
                raise TimeoutError("descarga demasiado lenta")
            if sum(len(p) for p in partes) > 15_000_000:
                raise ValueError("archivo demasiado grande")
    datos = b"".join(partes)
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


FIGURA = re.compile(
    r'<figure><img src="((?:' + re.escape(SITIO) + r')?/(img/[^"]+?)\.(jpg|jpeg|png))"([^>]*?)\s*/>'
)


def webp_de(rel_sin_ext, ext):
    """Crea (si falta) la copia WebP de una foto local. Devuelve (ancho, alto) o None."""
    origen = os.path.join(RAIZ, rel_sin_ext + "." + ext)
    if not os.path.exists(origen):
        return None
    destino = os.path.join(RAIZ, rel_sin_ext + ".webp")
    with Image.open(origen) as im:
        tam = im.size
        if not os.path.exists(destino) or os.path.getmtime(destino) < os.path.getmtime(origen):
            im.convert("RGB").save(destino, "WEBP", quality=78, method=6)
    return tam


def fotos_rapidas():
    """Pasa la foto principal de cada nota a <picture> con WebP, ancho/alto y prioridad alta."""
    cambiadas = 0
    for ruta in glob.glob(os.path.join(RAIZ, "notas", "*.html")):
        with open(ruta, encoding="utf-8") as f:
            pagina = f.read()

        def cambiar(m):
            src, rel, ext, resto = m.group(1), m.group(2), m.group(3), m.group(4)
            try:
                tam = webp_de(rel, ext)
            except Exception as e:
                print("WebP FALLÓ", rel, e, file=sys.stderr)
                return m.group(0)
            if not tam:
                return m.group(0)
            webp = src[: -len(ext)] + "webp"
            return (f'<figure><picture><source srcset="{webp}" type="image/webp" />'
                    f'<img src="{src}" width="{tam[0]}" height="{tam[1]}" fetchpriority="high"{resto} /></picture>')

        nueva = FIGURA.sub(cambiar, pagina, count=1)
        if nueva != pagina:
            with open(ruta, "w", encoding="utf-8") as f:
                f.write(nueva)
            cambiadas += 1
    print(f"Fotos rápidas (WebP + medidas): {cambiadas} notas actualizadas.")


FALLIDAS = os.path.join(RAIZ, "herramientas", "fotos_fallidas.json")
INTENTOS_MAX = 2          # una foto que falló 2 veces no se vuelve a intentar (queda externa)
PRESUPUESTO_S = 8 * 60    # tiempo máximo de descargas por corrida (el workflow corta a los 15 min)


def main():
    inicio = time.time()
    try:
        with open(FALLIDAS, encoding="utf-8") as f:
            fallidas = json.load(f)
    except Exception:
        fallidas = {}
    lista = externas()
    pendientes = [(n, u) for n, u in lista if fallidas.get(u, 0) < INTENTOS_MAX]
    print(f"Fotos externas: {len(lista)} ({len(lista) - len(pendientes)} descartadas por fallar antes)")
    ok = 0
    for nid, url in pendientes:
        if time.time() - inicio > PRESUPUESTO_S:
            print("Tiempo agotado: el resto queda para la próxima corrida.")
            break
        try:
            local = guardar(nid, bajar(url))
            reemplazar(url, local)
            fallidas.pop(url, None)
            ok += 1
            print("OK   ", nid, "<-", url[:90])
        except Exception as e:
            fallidas[url] = fallidas.get(url, 0) + 1
            print("FALLÓ", nid, "<-", url[:90], "|", str(e)[:120], file=sys.stderr)
    with open(FALLIDAS, "w", encoding="utf-8") as f:
        json.dump(fallidas, f, ensure_ascii=False, indent=0, sort_keys=True)
    print(f"Listo: {ok} guardadas, {len(lista) - ok} quedan externas.")
    fotos_rapidas()
    try:
        import feeds
        feeds.main()
        import secciones
        secciones.main()
    except Exception as e:
        print("Aviso: no se actualizaron los feeds o las secciones:", e)


if __name__ == "__main__":
    main()
