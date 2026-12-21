#!/usr/bin/env python3
"""Publica las notas que el dueño carga a mano desde la página privada /cargar del portal.

La página sube la foto a img/notas/<id>.jpg y deja un JSON en herramientas/manuales/<id>.json.
GitHub Actions ("Nota manual", .github/workflows/nota-manual.yml) corre este script, que:
  1. arma cada nota en el formato de publicar.py (fecha de hoy, cola para Instagram, hashtags),
  2. la publica con publicar.py (portada, página de la nota, sitemap, feeds, secciones),
  3. si se pidió, la agrega a herramientas/redes/cola.json para que se genere la placa,
  4. mueve el JSON a herramientas/manuales/hechas/.

Formato del JSON que deja la página:
  {"id": "...", "categoria": "Alcorta", "titular": "...", "bajada": "...",
   "parrafos": ["...", "..."], "foto": "img/notas/<id>.jpg", "foto_de": "...", "fuente": "...",
   "redes": true}
Uso: python3 herramientas/publicar_manual.py
"""
import datetime as dt
import glob
import html
import json
import os
import re
import subprocess
import sys
from zoneinfo import ZoneInfo

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
CARPETA = os.path.join(AQUI, "manuales")
HECHAS = os.path.join(CARPETA, "hechas")
COLA = os.path.join(AQUI, "redes", "cola.json")
AR = ZoneInfo("America/Argentina/Buenos_Aires")
DIAS = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre",
         "octubre", "noviembre", "diciembre"]
CATEGORIAS = ["Alcorta", "Región", "Policiales", "Provincia", "Nación", "Internacional", "Deportes",
              "Cultura", "Economía"]


def limpio(s):
    return re.sub(r"\s+", " ", str(s or "")).strip()


def hashtag(t):
    t = re.sub(r"[^\wáéíóúñü ]", "", t, flags=re.I)
    return "#" + "".join(p[:1].upper() + p[1:] for p in t.split())


def armar(m, hoy):
    fecha = f"{DIAS[hoy.weekday()]} {hoy.day} de {MESES[hoy.month - 1]} de {hoy.year}"
    cat = m.get("categoria") if m.get("categoria") in CATEGORIAS else "Alcorta"
    parrafos = [limpio(p) for p in m.get("parrafos", []) if limpio(p)]
    if not parrafos:
        raise ValueError("la nota no tiene texto")
    fuente = limpio(m.get("fuente")) or "Noticias Alcorta y Zona"
    foto_de = limpio(m.get("foto_de")) or fuente
    titular = limpio(m.get("titular"))
    bajada = limpio(m.get("bajada")) or parrafos[0][:200]
    lugar = titular.split(":")[0] if ":" in titular[:40] else cat
    tags = " ".join(dict.fromkeys([hashtag(lugar), hashtag(cat), "#NoticiasAlcorta"]))
    return {
        "id": m["id"], "categoria": cat, "fecha": fecha, "fecha_iso": hoy.date().isoformat(),
        "foto": m["foto"], "alt": limpio(m.get("alt")) or titular,
        "pieVideo": f"{limpio(m.get('pie')) + ' ' if limpio(m.get('pie')) else ''}Foto: {foto_de}. "
                    f"Fuente: {fuente}, {hoy.day} de {MESES[hoy.month - 1]} de {hoy.year}.",
        "titular": titular, "bajada": bajada,
        "cuerpo": parrafos + [fecha + ".", "📰 Nota completa y audio en noticiasalcortayzona.com (link en bio)", tags],
    }


def poner_video(n):
    """Si la nota trae video propio (video/<id>.mp4), lo pone en la página en lugar de la foto."""
    ruta = os.path.join(RAIZ, "notas", n["id"] + ".html")
    if not os.path.exists(os.path.join(RAIZ, "video", n["id"] + ".mp4")) or not os.path.exists(ruta):
        return False
    with open(ruta, encoding="utf-8") as f:
        s = f.read()
    i = s.find('<div class="texto-nota">')
    a = s.rfind("<figure", 0, i) if i > 0 else -1
    b = s.find("</figure>", a) if a >= 0 else -1
    if a < 0 or not a < b < i:
        return False
    pie = html.escape(n["pieVideo"].replace("Foto: captura de video. ", ""))
    s = (s[:a] + f'<figure><video controls playsinline preload="metadata" poster="/{n["foto"]}" '
         f'src="/video/{n["id"]}.mp4"></video><figcaption>{pie}</figcaption></figure>' + s[b + 9:])
    with open(ruta, "w", encoding="utf-8") as f:
        f.write(s)
    return True


def main():
    pendientes = sorted(glob.glob(os.path.join(CARPETA, "*.json")))
    if not pendientes:
        print("Nota manual: no hay notas para publicar.")
        return
    hoy = dt.datetime.now(AR)
    os.makedirs(HECHAS, exist_ok=True)
    notas, a_redes = [], []
    for ruta in pendientes:
        with open(ruta, encoding="utf-8") as f:
            m = json.load(f)
        if os.path.exists(os.path.join(RAIZ, "notas", m["id"] + ".html")):
            print("Ya estaba publicada:", m["id"])
        elif not os.path.exists(os.path.join(RAIZ, m.get("foto", "-"))):
            print("Falta la foto de", m["id"], "— se reintenta en la próxima corrida")
            continue
        else:
            n = armar(m, hoy)
            notas.append(n)
            if m.get("redes"):
                a_redes.append(n)
        os.replace(ruta, os.path.join(HECHAS, os.path.basename(ruta)))
    if not notas:
        return
    tmp = os.path.join(os.environ.get("RUNNER_TEMP", "/tmp"), "manual.json")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(notas, f, ensure_ascii=False, indent=1)
    subprocess.run([sys.executable, os.path.join(AQUI, "publicar.py"), tmp], check=True)
    con_video = {n["id"] for n in notas if poner_video(n)}
    if a_redes:
        cola = json.load(open(COLA, encoding="utf-8")) if os.path.exists(COLA) else []
        for n in a_redes:
            if not any(c.get("id") == n["id"] for c in cola):
                cola.append({k: n[k] for k in ("id", "categoria", "fecha", "titular", "bajada", "foto")})
                if n["id"] in con_video:
                    cola[-1]["video"] = f"video/{n['id']}.mp4"
        with open(COLA, "w", encoding="utf-8") as f:
            json.dump(cola, f, ensure_ascii=False, indent=2)
    with open(os.path.join(AQUI, "registro.txt"), "a", encoding="utf-8") as f:
        f.write(f"{hoy:%Y-%m-%d %H:%M} | notas: {len(notas)} ({', '.join(n['id'] for n in notas)}) | "
                f"cargadas a mano por el dueño desde /cargar | redes: {len(a_redes)} a cola.json para placa\n")
    print("Nota manual: publicadas", ", ".join(n["id"] for n in notas))


if __name__ == "__main__":
    main()
