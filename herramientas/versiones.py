#!/usr/bin/env python3
"""Pone un número de versión a los scripts y estilos del portal en todas las páginas.

Cloudflare le dice al navegador que guarde los .js y .css por 4 horas, así que un cambio en
/vitrina.js (anuncios), /app.js o /medicion.js podía tardar horas en verse en algunas PC.
Este script agrega ?v=<huella del archivo> a cada referencia (src="/vitrina.js?v=1a2b3c4d").
La huella cambia solo cuando cambia el archivo: entonces el navegador baja la versión nueva al
instante, y mientras no cambie sigue usando su copia.

También se asegura de que cada página lleve, al principio del <head>, el aviso que manda
www.noticiasalcortayzona.com a noticiasalcortayzona.com (sin www): para el navegador son dos sitios
distintos, cada uno con su propia copia guardada, y así todos ven siempre el mismo portal.

Lo llama secciones.py (en cada tanda) y GitHub Actions (.github/workflows/versiones.yml) cada vez
que se sube un cambio a un .js o .css. Uso manual: python3 herramientas/versiones.py
"""
import glob
import hashlib
import os
import re

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARCHIVOS = ["vitrina.js", "app.js", "medicion.js", "portal.js", "fuentes/fuentes.css"]


def huella(ruta):
    with open(os.path.join(RAIZ, ruta), "rb") as f:
        return hashlib.sha1(f.read()).hexdigest()[:8]


UNA_DIRECCION = ('<script>/* una sola dirección: sin www */if(location.hostname.indexOf("www.")===0)'
                 'location.replace("https://noticiasalcortayzona.com"+location.pathname+location.search+location.hash);</script>')


def main():
    patrones = []
    for a in ARCHIVOS:
        if os.path.exists(os.path.join(RAIZ, a)):
            patrones.append((re.compile(r'(=")/' + re.escape(a) + r'(?:\?v=[0-9a-f]*)?(")'), "/" + a + "?v=" + huella(a)))
    paginas = (glob.glob(os.path.join(RAIZ, "*.html")) + glob.glob(os.path.join(RAIZ, "notas", "*.html"))
               + glob.glob(os.path.join(RAIZ, "seccion", "*.html")))
    cambiadas = 0
    for p in paginas:
        with open(p, encoding="utf-8") as f:
            t = f.read()
        n = t
        if "una sola dirección: sin www" not in n:
            n = n.replace("<head>", "<head>\n    " + UNA_DIRECCION, 1)
        for pat, ruta in patrones:
            n = pat.sub(lambda m: m.group(1) + ruta + m.group(2), n)
        if n != t:
            with open(p, "w", encoding="utf-8") as f:
                f.write(n)
            cambiadas += 1
    print(f"Versiones: {cambiadas} páginas actualizadas.")


if __name__ == "__main__":
    main()
