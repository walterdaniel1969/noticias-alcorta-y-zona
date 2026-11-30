#!/usr/bin/env python3
"""Video diario "Las noticias de hoy en Alcorta y la zona" (vertical 1080x1920, para TikTok/Reels).

Toma las placas ya generadas del día (redes/<id>.jpg, de herramientas/redes/hechas.json, sin error),
hasta 6, y arma un video corto:
  1. Apertura con el logo y la fecha.
  2. Una escena por nota: la placa con un acercamiento suave sobre su propio fondo desenfocado,
     el contador (1/5…) y una voz que lee el titular (Piper, es_AR "daniela", la misma del portal).
  3. Cierre: "Notas completas en noticiasalcortayzona.com".
Música de fondo propia (herramientas/redes/musica.py), bajita debajo de la voz.

Lo corre GitHub Actions (.github/workflows/resumen.yml). Uso:
  python3 herramientas/redes/resumen_diario.py --modelo voz/es_AR-daniela-high.onnx [--fecha 2026-11-30]
Salida: redes/resumen/resumen-AAAA-MM-DD.mp4
"""
import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys
import tempfile
import wave
from zoneinfo import ZoneInfo

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.dirname(AQUI))
from audios_notas import sintetizar, texto_para_leer  # noqa: E402

F = os.path.join(AQUI, "fuentes")
LOGO = os.path.join(AQUI, "logo.png")
W, H, FPS = 1080, 1920, 30
ROJO = (214, 18, 48)
AMARILLO = (255, 212, 0)
BLANCO = (255, 255, 255)
OSCURO = (12, 12, 16)
FUNDIDO = 0.35
MAX_NOTAS = 6
DIAS = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre",
         "octubre", "noviembre", "diciembre"]


def fuente(tam, cual="Montserrat-ExtraBold.ttf"):
    return ImageFont.truetype(os.path.join(F, cual), tam)


def fecha_larga(d):
    return f"{DIAS[d.weekday()]} {d.day} de {MESES[d.month - 1]} de {d.year}"


def notas_del_dia(fecha):
    with open(os.path.join(AQUI, "hechas.json"), encoding="utf-8") as f:
        hechas = json.load(f)
    clave = fecha_larga(fecha)
    res = []
    for h in hechas:
        if h.get("error") or h.get("fecha") != clave:
            continue
        arch = os.path.join(RAIZ, h.get("archivo") or "")
        if arch.endswith(".jpg") and os.path.exists(arch):
            res.append({**h, "placa": arch})
    return res[:MAX_NOTAS]


def duracion_wav(ruta):
    with wave.open(ruta) as w:
        return w.getnframes() / w.getframerate()


def centrado(d, y, texto, f, color, sombra=True):
    ancho = d.textlength(texto, font=f)
    x = (W - ancho) / 2
    if sombra:
        d.text((x + 3, y + 4), texto, font=f, fill=(0, 0, 0))
    d.text((x, y), texto, font=f, fill=color)


def envolver(d, texto, f, ancho):
    lineas, actual = [], ""
    for p in texto.split():
        prueba = (actual + " " + p).strip()
        if d.textlength(prueba, font=f) <= ancho:
            actual = prueba
        else:
            lineas.append(actual)
            actual = p
    if actual:
        lineas.append(actual)
    return lineas


def fondo_de(img):
    """La imagen cubriendo todo el cuadro, desenfocada y oscurecida."""
    esc = max(W / img.width, H / img.height)
    f = img.resize((int(img.width * esc) + 1, int(img.height * esc) + 1), Image.LANCZOS)
    x, y = (f.width - W) // 2, (f.height - H) // 2
    f = f.crop((x, y, x + W, y + H)).filter(ImageFilter.GaussianBlur(38))
    return Image.blend(f, Image.new("RGB", (W, H), OSCURO), 0.45)


def cuadro_apertura(fecha, logo):
    im = Image.new("RGB", (W, H), OSCURO)
    d = ImageDraw.Draw(im)
    for i in range(-H, W, 120):
        d.polygon([(i, 0), (i + 60, 0), (i + 60 + H, H), (i + H, H)], fill=(24, 24, 30))
    lg = logo.resize((560, 560), Image.LANCZOS)
    im.paste(lg, ((W - 560) // 2, 430), lg)
    centrado(d, 1080, "LAS NOTICIAS", fuente(112), BLANCO)
    centrado(d, 1210, "DE HOY", fuente(112), AMARILLO)
    fecha_txt, ff = fecha_larga(fecha).upper(), fuente(42)
    ancho = d.textlength(fecha_txt, font=ff) + 90
    d.rounded_rectangle(((W - ancho) / 2, 1390, (W + ancho) / 2, 1486), radius=48, fill=ROJO)
    centrado(d, 1413, fecha_txt, ff, BLANCO, sombra=False)
    centrado(d, 1560, "ALCORTA Y LA ZONA", fuente(50), (200, 200, 200), sombra=False)
    return im


def cuadro_cierre(logo):
    im = Image.new("RGB", (W, H), ROJO)
    d = ImageDraw.Draw(im)
    lg = logo.resize((440, 440), Image.LANCZOS)
    im.paste(lg, ((W - 440) // 2, 480), lg)
    centrado(d, 1010, "NOTAS COMPLETAS EN", fuente(58), BLANCO)
    d.rounded_rectangle((90, 1110, W - 90, 1230), radius=60, fill=BLANCO)
    centrado(d, 1135, "noticiasalcortayzona.com", fuente(62), ROJO, sombra=False)
    centrado(d, 1330, "Seguinos para enterarte", fuente(54), BLANCO)
    centrado(d, 1405, "de todo lo que pasa", fuente(54), BLANCO)
    centrado(d, 1480, "en Alcorta y la zona", fuente(54), AMARILLO)
    return im


def escena_nota(placa, i, total):
    """Devuelve una función t (0..1) -> cuadro, con la placa acercándose suave."""
    img = Image.open(placa).convert("RGB")
    fondo = fondo_de(img)
    d = ImageDraw.Draw(fondo)
    d.rounded_rectangle((W // 2 - 260, 150, W // 2 + 260, 250), radius=50, fill=ROJO)
    centrado(d, 170, f"NOTICIA {i} DE {total}", fuente(50), BLANCO, sombra=False)
    centrado(d, 1750, "noticiasalcortayzona.com", fuente(44), BLANCO)
    base_w = 960
    base_h = int(img.height * base_w / img.width)

    def cuadro(t):
        z = 1.0 + 0.05 * t
        w, h = int(base_w * z), int(base_h * z)
        im = fondo.copy()
        im.paste(img.resize((w, h), Image.BILINEAR), ((W - w) // 2, (H - h) // 2 + 20))
        return im
    return cuadro


def texto_voz(n):
    t = texto_para_leer({"titular": n["titular"], "bajada": ""})
    return re.sub(r"^([^:]{2,40}):\s*", r"\1. ", t)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--modelo", required=True)
    ap.add_argument("--fecha", help="AAAA-MM-DD (por defecto, hoy en Argentina)")
    a = ap.parse_args()
    fecha = dt.date.fromisoformat(a.fecha) if a.fecha else dt.datetime.now(ZoneInfo("America/Argentina/Buenos_Aires")).date()
    notas = notas_del_dia(fecha)
    if not notas:
        print("No hay placas del día; no se arma el video.")
        return
    from piper import PiperVoice
    voz = PiperVoice.load(a.modelo)
    logo = Image.open(LOGO).convert("RGBA")
    salida = os.path.join(RAIZ, "redes", "resumen", f"resumen-{fecha.isoformat()}.mp4")
    os.makedirs(os.path.dirname(salida), exist_ok=True)

    with tempfile.TemporaryDirectory() as tmp:
        # 1) voces
        textos = [f"Estas son las noticias de hoy en Alcorta y la zona. {fecha_larga(fecha)}."]
        textos += [texto_voz(n) for n in notas]
        textos += ["Las notas completas, en noticias alcorta y zona punto com. Seguinos para enterarte de todo."]
        tramos = []
        for k, t in enumerate(textos):
            wav = os.path.join(tmp, f"v{k}.wav")
            sintetizar(voz, t, wav)
            tramos.append((wav, duracion_wav(wav) + 0.6))
        # 2) escenas
        escenas = [lambda t, im=cuadro_apertura(fecha, logo): im]
        escenas += [escena_nota(n["placa"], i + 1, len(notas)) for i, n in enumerate(notas)]
        escenas += [lambda t, im=cuadro_cierre(logo): im]
        total = sum(d for _, d in tramos)
        # 3) video cuadro a cuadro
        video = os.path.join(tmp, "video.mp4")
        p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                              "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                              "-pix_fmt", "yuv420p", video], stdin=subprocess.PIPE)
        inicio = 0.0
        for k, (esc, (_, dur)) in enumerate(zip(escenas, tramos)):
            n = int(round(dur * FPS))
            sig = escenas[k + 1] if k + 1 < len(escenas) else None
            for f in range(n):
                t = f / max(1, n - 1)
                im = esc(t)
                falta = (n - f) / FPS
                if sig and falta < FUNDIDO:
                    im = Image.blend(im, sig(0.0), 1 - falta / FUNDIDO)
                p.stdin.write(im.tobytes())
            inicio += dur
        p.stdin.close()
        p.wait()
        # 4) audio: voces en fila + música bajita
        lista = os.path.join(tmp, "voces.txt")
        with open(lista, "w") as fl:
            for wav, dur in tramos:
                rel = os.path.join(tmp, os.path.basename(wav) + ".pad.wav")
                subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", wav, "-af", f"apad=whole_dur={dur:.3f}",
                                "-ar", "48000", "-ac", "1", rel], check=True)
                fl.write(f"file '{rel}'\n")
        voces = os.path.join(tmp, "voces.wav")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lista, "-c", "copy", voces], check=True)
        musica = os.path.join(tmp, "musica.wav")
        r = subprocess.run([sys.executable, os.path.join(AQUI, "musica.py"), musica, f"{total:.2f}",
                            "--final", f"{total - 1.2:.2f}"])
        entradas = ["-i", video, "-i", voces] + (["-i", musica] if r.returncode == 0 and os.path.exists(musica) else [])
        if len(entradas) == 6:
            filtro = ("[1:a]loudnorm=I=-15:TP=-1.5[v];[2:a]volume=0.16[m];"
                      "[v][m]amix=inputs=2:duration=first:normalize=0[a]")
        else:
            filtro = "[1:a]loudnorm=I=-15:TP=-1.5[a]"
        subprocess.run(["ffmpeg", "-y", "-v", "error", *entradas, "-filter_complex", filtro, "-map", "0:v", "-map", "[a]",
                        "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", salida],
                       check=True)
    print(f"Listo: {salida} ({len(notas)} notas, {total:.1f} s)")


if __name__ == "__main__":
    main()
