#!/usr/bin/env python3
"""Verificación antes de publicar (guía, sección 0). Junta en una sola imagen la foto de la nota, la placa y
cuadros del Reel, e imprime titular, bajada, texto y pie, para confirmar que todo es de ESA noticia.

Uso: python3 -I herramientas/revisar.py <id> [<id> ...]     -> /tmp/revisar-<id>.jpg (mirarla con Read)
No bloquea nada: solo muestra.
"""
import html
import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.request

from PIL import Image

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def limpio(t):
    return html.unescape(re.sub(r"<[^>]+>", " ", t)).strip()


def bajar(url, destino):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (NoticiasAlcorta revision)"})
    with urllib.request.urlopen(req, timeout=90) as r, open(destino, "wb") as f:
        f.write(r.read())
    return destino


def revisar(nid):
    with open(os.path.join(RAIZ, "notas", nid + ".html"), encoding="utf-8") as f:
        t = f.read()

    def uno(patron):
        m = re.search(patron, t, re.S)
        return m.group(1) if m else ""

    print("\n=====", nid)
    print("TITULAR:", limpio(uno(r"<h1>(.*?)</h1>")))
    print("BAJADA: ", limpio(uno(r'<p class="bajada">(.*?)</p>')))
    for p in re.findall(r"<p>(.*?)</p>", uno(r'<div class="texto-nota">(.*?)</div>'), re.S):
        print("  -", limpio(p))
    print("PIE:    ", limpio(uno(r"<figcaption>(.*?)</figcaption>")))
    foto = html.unescape(uno(r'og:image" content="([^"]+)"'))
    print("FOTO:   ", foto)
    base = os.path.splitext(os.path.basename(foto))[0]
    if base != nid and os.path.exists(os.path.join(RAIZ, "notas", base + ".html")):
        print("ATENCIÓN: esta foto es de OTRA nota:", base)

    with tempfile.TemporaryDirectory() as tmp:
        imagenes = []
        try:
            local = os.path.join(RAIZ, re.sub(r"^https://(www\.)?noticiasalcortayzona\.com/", "", foto))
            imagenes.append(Image.open(local if os.path.exists(local) else bajar(foto, tmp + "/foto")).convert("RGB"))
        except Exception as e:
            print("No se pudo abrir la foto (mirala en la placa):", e)
        placa = os.path.join(RAIZ, "redes", nid + ".jpg")
        if os.path.exists(placa):
            imagenes.append(Image.open(placa).convert("RGB"))
        with open(os.path.join(RAIZ, "herramientas/redes/hechas.json"), encoding="utf-8") as f:
            hecha = next((x for x in reversed(json.load(f)) if x.get("id") == nid), {})
        video = os.path.join(RAIZ, "redes", nid + ".mp4")
        try:
            if not os.path.exists(video):
                video = bajar(hecha["reel"], tmp + "/reel.mp4") if hecha.get("reel") else ""
            if video:
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", video, "-vf", "fps=1/3,scale=270:-1",
                                "-frames:v", "10", tmp + "/c%02d.png"], check=True)
                imagenes += [Image.open(os.path.join(tmp, c)).convert("RGB")
                             for c in sorted(os.listdir(tmp)) if c.startswith("c") and c.endswith(".png")]
        except Exception as e:
            print("NO SE PUDO VER EL REEL:", e)
        if not imagenes:
            print("SIN IMÁGENES PARA MIRAR")
            return
        alto = 480
        tiras = [im.resize((max(1, round(im.width * alto / im.height)), alto)) for im in imagenes]
        filas, fila, ancho = [], [], 0
        for im in tiras:
            if fila and ancho + im.width > 1800:
                filas.append(fila)
                fila, ancho = [], 0
            fila.append(im)
            ancho += im.width + 6
        filas.append(fila)
        hoja = Image.new("RGB", (max(sum(i.width + 6 for i in f) for f in filas), len(filas) * (alto + 6)), "white")
        for y, f in enumerate(filas):
            x = 0
            for im in f:
                hoja.paste(im, (x, y * (alto + 6)))
                x += im.width + 6
        salida = f"/tmp/revisar-{nid}.jpg"
        hoja.save(salida, quality=85)
        print("MIRAR CON READ:", salida)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    for nid in sys.argv[1:]:
        revisar(nid)
