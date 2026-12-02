#!/usr/bin/env python3
"""Control de "todos ven lo mismo y actualizado" en el portal (revisa los archivos del repositorio).

Revisa que:
  1. Cada página lleve el aviso que manda www.noticiasalcortayzona.com al portal sin www.
  2. Cada página cargue vitrina.js, app.js, medicion.js y fuentes.css con el ?v= de la versión actual.
  3. No quede ningún nombre que bloqueen los bloqueadores de anuncios (anuncios.js, carpeta anuncios/,
     clases espacio-pub / pub-...).
  4. Estén los espacios de publicidad: portada-1 y portada-2 en la portada, y el de cada nota.
  5. Estén _headers (páginas y scripts sin copia vieja), sw.js con VERSION y las redirecciones de _redirects.
  6. Cada anuncio de vitrina.js apunte a un archivo que exista, con nombre neutro, y avisa los vencidos.

Uso:
  python3 herramientas/control_portal.py            # solo revisa
  python3 herramientas/control_portal.py --arreglar # corrige lo que se puede (versiones y aviso www)
Termina con código 0 si todo está bien y 1 si queda algún problema.
"""
import datetime as dt
import glob
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import versiones  # noqa: E402

RAIZ = versiones.RAIZ
PLANTILLA_NOTA = os.path.join(RAIZ, "notas", "acrobatas-ice-libertad.html")
PROHIBIDOS = [
    (r'/anuncios\.js', "script con nombre anuncios.js"),
    (r'"/anuncios/', "carpeta anuncios/"),
    (r'/img/anuncios/', "carpeta img/anuncios/"),
    (r'class="[^"]*\bespacio-pub\b', "clase espacio-pub"),
    (r'class="[^"]*\bpub-[a-z]', "clase pub-..."),
]


def paginas():
    return sorted(glob.glob(os.path.join(RAIZ, "*.html")) + glob.glob(os.path.join(RAIZ, "notas", "*.html"))
                  + glob.glob(os.path.join(RAIZ, "seccion", "*.html")))


def leer(ruta):
    with open(ruta, encoding="utf-8") as f:
        return f.read()


def revisar():
    problemas, avisos = [], []
    huellas = {a: versiones.huella(a) for a in versiones.ARCHIVOS if os.path.exists(os.path.join(RAIZ, a))}
    for a in versiones.ARCHIVOS:
        if a not in huellas:
            problemas.append(f"falta el archivo /{a}")

    sin_www, versiones_viejas, prohibidos = [], {}, {}
    for p in paginas():
        t = leer(p)
        nombre = os.path.relpath(p, RAIZ)
        if "<head>" in t and "una sola dirección: sin www" not in t:
            sin_www.append(nombre)
        for a, h in huellas.items():
            refs = re.findall(r'="/' + re.escape(a) + r'(\?v=[0-9a-f]*)?"', t)
            if any(r != "?v=" + h for r in refs):
                versiones_viejas.setdefault(a, []).append(nombre)
        for pat, que in PROHIBIDOS:
            if re.search(pat, t):
                prohibidos.setdefault(que, []).append(nombre)
    notas_sin_espacio = [os.path.relpath(p, RAIZ) for p in glob.glob(os.path.join(RAIZ, "notas", "*.html"))
                         if 'data-espacio="nota"' not in leer(p)]
    if notas_sin_espacio:
        problemas.append(f"{len(notas_sin_espacio)} notas sin espacio de publicidad (ej.: {notas_sin_espacio[0]})")
    if sin_www:
        problemas.append(f"{len(sin_www)} páginas sin el aviso www → sin www (ej.: {sin_www[0]})")
    for a, ps in versiones_viejas.items():
        problemas.append(f"{len(ps)} páginas con /{a} sin la versión actual (ej.: {ps[0]})")
    for que, ps in prohibidos.items():
        problemas.append(f"{len(ps)} páginas con {que}, que bloquean los bloqueadores de anuncios (ej.: {ps[0]})")
    for viejo in ["anuncios.js", "anuncios", os.path.join("img", "anuncios")]:
        if os.path.exists(os.path.join(RAIZ, viejo)):
            problemas.append(f"existe {viejo}: tiene que llamarse vitrina (los bloqueadores lo ocultan)")

    portada = leer(os.path.join(RAIZ, "index.html"))
    for esp in ["portada-1", "portada-2"]:
        if not re.search(r'class="vitrina" data-espacio="' + esp + '"', portada):
            problemas.append(f"falta el espacio de publicidad {esp} en la portada")
    if 'data-espacio="nota"' not in portada:
        problemas.append("falta el espacio de publicidad de las notas abiertas desde la portada")
    if os.path.exists(PLANTILLA_NOTA) and 'class="vitrina" data-espacio="nota"' not in leer(PLANTILLA_NOTA):
        problemas.append("falta el espacio de publicidad en la plantilla de notas")
    for nombre, t in [("portada", portada)] + ([("plantilla de notas", leer(PLANTILLA_NOTA))] if os.path.exists(PLANTILLA_NOTA) else []):
        if '<script src="/vitrina.js' not in t:
            problemas.append(f"la {nombre} no carga /vitrina.js")

    cab = os.path.join(RAIZ, "_headers")
    if not os.path.exists(cab) or not re.search(r"^/\*\s*\n\s+Cache-Control: no-cache", leer(cab), re.M):
        problemas.append("_headers no tiene la regla /* Cache-Control: no-cache")
    elif "/sw.js" not in leer(cab):
        problemas.append("_headers no tiene la regla de /sw.js")
    if not re.search(r'const VERSION = "v\d+";', leer(os.path.join(RAIZ, "sw.js"))):
        problemas.append("sw.js no tiene VERSION")
    red = leer(os.path.join(RAIZ, "_redirects")) if os.path.exists(os.path.join(RAIZ, "_redirects")) else ""
    for linea in ["/anuncios.js /vitrina.js 301", "/anuncios/* /vitrina/:splat 301"]:
        if linea not in red:
            problemas.append(f"falta en _redirects: {linea}")

    vit = leer(os.path.join(RAIZ, "vitrina.js")) if "vitrina.js" in huellas else ""
    m = re.search(r"var ANUNCIOS = \[(.*?)\n\];", vit, re.S)
    if vit and not m:
        problemas.append("no encuentro la lista ANUNCIOS en vitrina.js")
    hoy = dt.date.today().isoformat()
    if m:
        for bloque in re.findall(r"\{(.*?)\}", m.group(1), re.S):
            nom = (re.search(r'anunciante:\s*"([^"]*)"', bloque) or [None, "?"])[1]
            for campo in ["html", "imagen", "imagenMovil"]:
                v = re.search(campo + r':\s*"([^"]*)"', bloque)
                if not v:
                    continue
                ruta = v.group(1)
                if re.search(r"anuncio|/ads?/|banner|publicidad", ruta, re.I):
                    problemas.append(f"anuncio {nom}: {ruta} tiene un nombre que bloquean los bloqueadores")
                if ruta.startswith("/") and not os.path.exists(os.path.join(RAIZ, ruta.lstrip("/"))):
                    problemas.append(f"anuncio {nom}: no existe {ruta}")
            hasta = re.search(r'hasta:\s*"([^"]*)"', bloque)
            if hasta and hasta.group(1) < hoy:
                avisos.append(f"el anuncio {nom} venció el {hasta.group(1)} (ya no se muestra)")
            if re.search(r"demo:\s*true", bloque):
                avisos.append(f"el anuncio {nom} es demo: solo se ve con ?demo=1")
    return problemas, avisos


def main():
    arreglar = "--arreglar" in sys.argv
    problemas, avisos = revisar()
    arreglados = []
    if arreglar and problemas:
        antes = set(problemas)
        versiones.main()
        problemas, avisos = revisar()
        arreglados = sorted(antes - set(problemas))
    for a in arreglados:
        print("ARREGLADO:", a)
    for p in problemas:
        print("PROBLEMA:", p)
    for a in avisos:
        print("AVISO:", a)
    if not problemas:
        print("OK: todas las páginas cargan la publicidad y los scripts actuales, con una sola dirección.")
    sys.exit(1 if problemas else 0)


if __name__ == "__main__":
    main()
