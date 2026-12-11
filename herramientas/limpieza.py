#!/usr/bin/env python3
"""Limpieza semanal de archivos pesados que ya no hacen falta.

- Audios de notas (audio/notas/<id>.mp3): se borran los de notas publicadas hace más de
  DIAS_AUDIO días que ya no están en la portada, y se quita el reproductor de esa nota
  (así la nota vieja no muestra un reproductor roto).
- Placas para redes (redes/<id>.jpg|.mp4): Metricool guarda su propia copia al programar,
  así que se borran las de notas publicadas hace más de DIAS_PLACA días.

Las notas, las fotos y los videos de las notas NO se tocan.
Uso: python3 herramientas/limpieza.py [--probar]   (--probar solo muestra qué borraría)
"""
import datetime as dt
import glob
import os
import re
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIAS_AUDIO = 30
DIAS_PLACA = 10
PROBAR = "--probar" in sys.argv


def fecha_nota(nid):
    ruta = os.path.join(RAIZ, "notas", nid + ".html")
    if not os.path.exists(ruta):
        return None
    with open(ruta, encoding="utf-8") as f:
        m = re.search(r'article:published_time" content="(\d{4}-\d{2}-\d{2})', f.read())
    return dt.date.fromisoformat(m.group(1)) if m else None


def ids_portada():
    with open(os.path.join(RAIZ, "index.html"), encoding="utf-8") as f:
        t = f.read()
    ini = t.index("const NOTICIAS = [")
    return set(re.findall(r'\n\s*id: "([^"]+)"', t[ini:t.index("\n    ];", ini)]))


def main():
    hoy = dt.date.today()
    portada = ids_portada()
    libre = 0
    audios = placas = 0
    for mp3 in glob.glob(os.path.join(RAIZ, "audio", "notas", "*.mp3")):
        nid = os.path.splitext(os.path.basename(mp3))[0]
        f = fecha_nota(nid)
        if nid in portada or not f or (hoy - f).days <= DIAS_AUDIO:
            continue
        libre += os.path.getsize(mp3)
        audios += 1
        if PROBAR:
            continue
        os.remove(mp3)
        ruta = os.path.join(RAIZ, "notas", nid + ".html")
        with open(ruta, encoding="utf-8") as fh:
            t = fh.read()
        nuevo = re.sub(r'[ \t]*<div class="audio-nota">.*?</div>\n?', "", t, count=1, flags=re.S)
        if nuevo != t:
            with open(ruta, "w", encoding="utf-8") as fh:
                fh.write(nuevo)
    for placa in glob.glob(os.path.join(RAIZ, "redes", "*")):
        if not placa.endswith((".jpg", ".png", ".mp4")):
            continue
        nid = os.path.splitext(os.path.basename(placa))[0]
        f = fecha_nota(nid)
        if not f or (hoy - f).days <= DIAS_PLACA:
            continue
        libre += os.path.getsize(placa)
        placas += 1
        if not PROBAR:
            os.remove(placa)
    accion = "Se borrarían" if PROBAR else "Borrados"
    print(f"{accion}: {audios} audios y {placas} placas ({libre / 1e6:.0f} MB).")


if __name__ == "__main__":
    main()
