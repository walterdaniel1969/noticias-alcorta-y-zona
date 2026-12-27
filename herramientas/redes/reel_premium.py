#!/usr/bin/env python3
"""Plantilla "Premium" de Reels 1080x1920 para Noticias Alcorta y Zona.

Dos formas de uso:

1) Edición completa desde tomas crudas (videos y fotos), con un guion JSON:
     python3 reel_premium.py --guion guion.json SALIDA.mp4 [--hasta SEG]

   guion.json:
   {
     "categoria": "Alcorta",
     "titular": "Alcorta: se inauguró la nueva guardia del SAMCo",
     "fecha": "Viernes 27 de noviembre de 2026",
     "subtitulos": true,                 # transcribe la voz (faster-whisper)
     "musica": "auto",                   # "auto" (por defecto): música original sin copyright compuesta
                                         # para el video (musica.py); o una ruta; o "no". Baja sola con la voz
     "audio": "original",                # "original" (sonido de las tomas), "musica" o "mezcla"
     "escenas": [
       {"archivo": "video/toma1.mp4", "desde": 2.0, "duracion": 4.5,
        "transicion": "latigo",          # latigo | zoom | barrido | luz | glitch | destello | corte
        "texto": {"estilo": "capitulo", "titulo": "Nueva sala de guardia", "subtitulo": "Hospital SAMCo"}},
       {"archivo": "img/foto.jpg", "duracion": 3.5,
        "texto": {"estilo": "dato", "valor": "3", "etiqueta": "ambulancias 0 km"}},
       {"archivo": "video/toma2.mp4", "desde": 10,  "duracion": 5,
        "texto": {"estilo": "cita", "texto": "Es un día histórico para Alcorta", "autor": "Presidente comunal"}},
       {"archivo": "video/toma3.mp4", "duracion": 4, "texto": {"estilo": "lugar", "texto": "Alcorta"}}
     ]
   }

2) Un solo video ya armado (lo usa generar.py para la cola de redes):
     python3 reel_premium.py VIDEO SALIDA.mp4 --categoria Alcorta --titular "..." [--fecha ...]
            [--sin-subtitulos] [--palabras palabras.json] [--hasta SEG]

Todo se anima cuadro a cuadro en Python (Pillow + numpy) y se codifica con ffmpeg:
  - Apertura "stinger" con franjas diagonales de la marca y el logo que estalla.
  - Logo que cae con rebote y destello de luz, categoría que se despliega, chip de fecha.
  - Titular palabra por palabra con resaltador amarillo pintándose detrás de la palabra clave;
    después se compacta en un zócalo con texto corrido.
  - Carteles por escena: "capitulo" (número + título revelado con máscara y subrayado que
    barre), "dato" (número que cuenta solo dentro de un anillo que se dibuja), "cita" (comillas
    que saltan y texto a máquina), "lugar" (pin que cae, rebota y deja ondas),
    "texto" (como la cita pero sin comillas: un dato de la nota).
  - Transiciones entre tomas: látigo con desenfoque de movimiento, zoom que atraviesa, barrido
    de marca, destello de luz cálida, glitch con cortes RGB y golpe de zoom.
  - Popups propios: "Leé la nota" (tarjeta de vidrio con toque animado) y "Seguinos" (campana
    que se balancea y botón + que se vuelve tilde).
  - Subtítulos con la palabra dicha dentro de un recuadro que salta.
  - Barra de progreso con punta luminosa, viñeta y corrección de color.
  - Cierre de 2,4 s con desenfoque, anillos, partículas, web, Instagram y botón SEGUIR.
  - Efectos de sonido sintetizados (whoosh, golpe, pop, campanita) bajo el audio normalizado.
Respeta la zona segura de Instagram (los botones de abajo y de la derecha quedan libres).
Requiere ffmpeg, Pillow y numpy (faster-whisper opcional, para subtítulos).
"""
import argparse
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
F = os.path.join(AQUI, "fuentes")
LOGO = os.path.join(AQUI, "logo.png")

W, H, FPS = 1080, 1920, 30
ROJO = (214, 18, 48)
AMARILLO = (255, 212, 0)
OSCURO = (12, 12, 16)
BLANCO = (255, 255, 255)
OUTRO = 2.4
SR = 48000
TRANS_D = 0.22          # mitad de la duración de cada transición (antes y después del corte)
ROTACION = ["latigo", "barrido", "zoom", "luz", "glitch", "latigo", "destello"]
EXT_FOTO = (".jpg", ".jpeg", ".png", ".webp")


# ------------------------------------------------------------------ utilidades
def fuente(tam, cual="black"):
    nombres = {"black": "Montserrat-ExtraBold.ttf", "bold": "DejaVuSans-Bold.ttf", "reg": "DejaVuSans.ttf",
               "serif": "PlayfairDisplay-Bold.ttf"}
    ruta = os.path.join(F, nombres[cual])
    if not os.path.exists(ruta):
        ruta = os.path.join(F, "DejaVuSans-Bold.ttf")
    return ImageFont.truetype(ruta, tam)


def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def prog(t, t0, d):
    return clamp((t - t0) / d) if d > 0 else (1.0 if t >= t0 else 0.0)


def out_cubic(p):
    return 1 - (1 - p) ** 3


def in_cubic(p):
    return p ** 3


def out_expo(p):
    return 1.0 if p >= 1 else 1 - 2 ** (-10 * p)


def in_out_cubic(p):
    return 4 * p ** 3 if p < 0.5 else 1 - (-2 * p + 2) ** 3 / 2


def out_back(p, s=1.9):
    p -= 1
    return 1 + (s + 1) * p ** 3 + s * p ** 2


def out_elastic(p):
    if p <= 0:
        return 0.0
    if p >= 1:
        return 1.0
    return 2 ** (-10 * p) * math.sin((p * 10 - 0.75) * (2 * math.pi) / 3) + 1


def out_bounce(p):
    n1, d1 = 7.5625, 2.75
    if p < 1 / d1:
        return n1 * p * p
    if p < 2 / d1:
        p -= 1.5 / d1
        return n1 * p * p + 0.75
    if p < 2.5 / d1:
        p -= 2.25 / d1
        return n1 * p * p + 0.9375
    p -= 2.625 / d1
    return n1 * p * p + 0.984375


def ventana(t, t0, dur, ent=0.45, sal=0.35):
    return prog(t, t0, ent), prog(t, t0 + dur - sal, sal)


def con_alpha(im, a):
    if a >= 0.999:
        return im
    im = im.copy()
    im.putalpha(im.getchannel("A").point(lambda v: int(v * a)))
    return im


def pegar(lienzo, spr, x, y, escala=1.0, alpha=1.0, rot=0.0, ancla=(0.5, 0.5)):
    """Pega un sprite RGBA en (x, y) según el ancla, con escala, opacidad y rotación."""
    if alpha <= 0.003 or escala <= 0.01:
        return
    s = spr
    if abs(escala - 1) > 0.004:
        s = s.resize((max(1, round(s.width * escala)), max(1, round(s.height * escala))), Image.BICUBIC)
    if abs(rot) > 0.05:
        s = s.rotate(rot, resample=Image.BICUBIC, expand=True)
    s = con_alpha(s, alpha)
    px, py = round(x - s.width * ancla[0]), round(y - s.height * ancla[1])
    x0, y0 = max(px, 0), max(py, 0)
    x1, y1 = min(px + s.width, W), min(py + s.height, H)
    if x1 <= x0 or y1 <= y0:
        return
    if (x0, y0, x1, y1) != (px, py, px + s.width, py + s.height):
        s = s.crop((x0 - px, y0 - py, x1 - px, y1 - py))
    lienzo.alpha_composite(s, (x0, y0))


def sombra(spr, radio=18, opac=150, dy=10, margen=40):
    base = Image.new("RGBA", (spr.width + 2 * margen, spr.height + 2 * margen), (0, 0, 0, 0))
    if opac:
        base.paste(Image.new("RGBA", spr.size, (0, 0, 0, opac)), (margen, margen + dy), spr)
        base = base.filter(ImageFilter.GaussianBlur(radio))
    base.alpha_composite(spr, (margen, margen))
    return base


def texto_con_sombra(texto, f, color=BLANCO, sombra_op=170, pad=24):
    d = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    bb = d.textbbox((0, 0), texto, font=f)
    im = Image.new("RGBA", (bb[2] + 2 * pad, bb[3] + 2 * pad), (0, 0, 0, 0))
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).text((pad, pad + 4), texto, font=f, fill=(0, 0, 0, sombra_op))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(7)))
    ImageDraw.Draw(im).text((pad, pad), texto, font=f, fill=color)
    return im


def pildora(texto, f, fondo, color=BLANCO, padx=30, alto=None, radio=None):
    d = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    bb = d.textbbox((0, 0), texto, font=f)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    alto = alto or th + 34
    im = Image.new("RGBA", (tw + 2 * padx, alto), (0, 0, 0, 0))
    dd = ImageDraw.Draw(im)
    dd.rounded_rectangle((0, 0, im.width - 1, alto - 1), radius=radio if radio is not None else alto // 2, fill=fondo)
    dd.text((padx - bb[0], (alto - th) // 2 - bb[1]), texto, font=f, fill=color)
    return im


def envolver(texto, f, ancho):
    d = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    lineas, cur = [], []
    for p in texto.split():
        if cur and d.textlength(" ".join(cur + [p]), font=f) > ancho:
            lineas.append(cur)
            cur = [p]
        else:
            cur.append(p)
    if cur:
        lineas.append(cur)
    return lineas


# ------------------------------------------------------------- iconos dibujados
def _lienzo(T):
    im = Image.new("RGBA", (T, T), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)


def icono_pin(tam=90, color=ROJO):
    s = 4
    im = Image.new("RGBA", (tam * s, int(tam * 1.3) * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    r = tam * s // 2
    d.ellipse((0, 0, 2 * r, 2 * r), fill=color)
    d.polygon([(r * 0.28, r * 1.55), (r * 1.72, r * 1.55), (r, im.height - 2)], fill=color)
    d.ellipse((r * 0.55, r * 0.55, r * 1.45, r * 1.45), fill=BLANCO)
    return im.resize((tam, int(tam * 1.3)), Image.LANCZOS)


def icono_campana(tam=80, color=AMARILLO):
    T = tam * 4
    im, d = _lienzo(T)
    d.pieslice((T * 0.15, T * 0.12, T * 0.85, T * 0.95), 180, 360, fill=color)
    d.rectangle((T * 0.15, T * 0.52, T * 0.85, T * 0.72), fill=color)
    d.rounded_rectangle((T * 0.05, T * 0.68, T * 0.95, T * 0.8), radius=T * 0.05, fill=color)
    d.ellipse((T * 0.4, T * 0.78, T * 0.6, T * 0.96), fill=color)
    d.ellipse((T * 0.44, T * 0.04, T * 0.56, T * 0.16), fill=color)
    return im.resize((tam, tam), Image.LANCZOS)


def icono_flecha(tam=46, color=OSCURO):
    T = tam * 4
    im, d = _lienzo(T)
    d.line([(T * 0.12, T * 0.5), (T * 0.82, T * 0.5)], fill=color, width=int(T * 0.14))
    d.line([(T * 0.52, T * 0.2), (T * 0.84, T * 0.5), (T * 0.52, T * 0.8)], fill=color, width=int(T * 0.14), joint="curve")
    return im.resize((tam, tam), Image.LANCZOS)


def icono_tilde(tam=44, color=BLANCO):
    T = tam * 4
    im, d = _lienzo(T)
    d.line([(T * 0.14, T * 0.52), (T * 0.4, T * 0.78), (T * 0.88, T * 0.24)], fill=color, width=int(T * 0.16), joint="curve")
    return im.resize((tam, tam), Image.LANCZOS)


def icono_mas(tam=44, color=BLANCO):
    T = tam * 4
    im, d = _lienzo(T)
    g = int(T * 0.16)
    d.rectangle((T // 2 - g // 2, T * 0.12, T // 2 + g // 2, T * 0.88), fill=color)
    d.rectangle((T * 0.12, T // 2 - g // 2, T * 0.88, T // 2 + g // 2), fill=color)
    return im.resize((tam, tam), Image.LANCZOS)


def anillo(radio, grosor, color, alpha=255):
    s = 2
    R = radio * s
    im = Image.new("RGBA", (2 * R + 4, 2 * R + 4), (0, 0, 0, 0))
    ImageDraw.Draw(im).ellipse((2, 2, 2 * R + 2, 2 * R + 2), outline=color + (alpha,), width=grosor * s)
    return im.resize((im.width // s, im.height // s), Image.LANCZOS)


class Anillos:
    """Anillos pre-dibujados por radio (de a 'paso' px), para ondas baratas."""

    def __init__(self, color, grosor, maximo, paso):
        self.c, self.g, self.max, self.paso, self.cache = color, grosor, maximo, paso, {}

    def __call__(self, r):
        r = int(clamp(r, 12, self.max)) // self.paso * self.paso
        if r not in self.cache:
            self.cache[r] = anillo(r, self.g, self.c)
        return self.cache[r]


# ------------------------------------------------------------------- análisis
def probar(ruta):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type,width,height",
                        "-of", "json", ruta], capture_output=True, text=True, check=True)
    j = json.loads(r.stdout)
    v = next(s for s in j["streams"] if s["codec_type"] == "video")
    audio = any(s["codec_type"] == "audio" for s in j["streams"])
    return float(j["format"].get("duration", 0) or 0), v["width"], v["height"], audio


def cortes_de_escena(video, dur, desde=0.0):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-ss", str(desde), "-t", str(dur), "-i", video, "-an", "-vf",
                        "scale=270:-2,select='gt(scene,0.34)',showinfo", "-f", "null", "-"],
                       capture_output=True, text=True)
    out = []
    for t in (float(m) for m in re.findall(r"pts_time:([0-9.]+)", r.stderr)):
        if 1.3 < t < dur - 0.6 and (not out or t - out[-1] > 1.2):
            out.append(t)
    return out[:40]


def transcribir_wav(ruta):
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        print("Aviso: faster-whisper no está instalado, sin subtítulos")
        return []
    try:
        modelo = WhisperModel("small", device="cpu", compute_type="int8")
        segs, _ = modelo.transcribe(ruta, language="es", word_timestamps=True, vad_filter=True)
        return [{"w": w.word.strip(), "s": w.start, "e": w.end} for s in segs for w in (s.words or []) if w.word.strip()]
    except Exception as e:
        print("Aviso: sin subtítulos:", e)
        return []


# -------------------------------------------------------------------- sonido
def _env(n, ataque, caida):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(ataque, 1e-4)) * np.exp(-np.maximum(0, t - ataque) / caida)


def sfx_whoosh(dur=0.55, sube=True, semilla=7):
    n = int(SR * dur)
    x = np.random.default_rng(semilla).standard_normal(n)
    espec = np.fft.rfft(x)
    fr = np.fft.rfftfreq(n, 1 / SR)
    centro = 900 if sube else 2200
    espec *= np.exp(-((np.log(fr + 1) - np.log(centro)) ** 2) / 1.2)
    x = np.fft.irfft(espec, n)
    t = np.linspace(0, 1, n)
    forma = np.sin(np.pi * t) ** 2 * ((0.4 + 0.6 * t) if sube else (1 - 0.6 * t))
    return x / (np.abs(x).max() + 1e-9) * forma * 0.8


def sfx_pop():
    n = int(SR * 0.16)
    t = np.arange(n) / SR
    f = 900 * np.exp(-t * 28) + 320
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * _env(n, 0.002, 0.045) * 0.7


def sfx_ding():
    n = int(SR * 0.9)
    t = np.arange(n) / SR
    x = np.sin(2 * np.pi * 1568 * t) + 0.5 * np.sin(2 * np.pi * 3136 * t) + 0.25 * np.sin(2 * np.pi * 2349 * t)
    return x * _env(n, 0.004, 0.22) * 0.35


def sfx_golpe():
    n = int(SR * 0.5)
    t = np.arange(n) / SR
    f = 110 * np.exp(-t * 9) + 42
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * _env(n, 0.003, 0.16) * 0.9


def sfx_tic():
    n = int(SR * 0.03)
    return np.random.default_rng(1).standard_normal(n) * _env(n, 0.0005, 0.006) * 0.25


def leer_wav_estereo(ruta):
    with wave.open(ruta) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
        return x.reshape(-1, w.getnchannels())


def escribir_wav(ruta, x):
    x = np.clip(x, -1, 1)
    if x.ndim == 1:
        x = x[:, None]
    with wave.open(ruta, "wb") as w:
        w.setnchannels(x.shape[1])
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((x * 32767).astype(np.int16).tobytes())


# --------------------------------------------------------------------- escenas
class Escena:
    def __init__(self, d, i, t0):
        self.archivo = d["archivo"] if os.path.isabs(d["archivo"]) else os.path.join(RAIZ, d["archivo"])
        if not os.path.exists(self.archivo) and os.path.exists(d["archivo"]):
            self.archivo = os.path.abspath(d["archivo"])
        self.foto = self.archivo.lower().endswith(EXT_FOTO)
        self.desde = float(d.get("desde", 0))
        if self.foto:
            self.dur = float(d.get("duracion", 3.5))
            self.vw, self.vh = Image.open(self.archivo).size
            self.audio = False
        else:
            largo, self.vw, self.vh, self.audio = probar(self.archivo)
            hasta = d.get("hasta")
            self.dur = float(d.get("duracion", (float(hasta) - self.desde) if hasta else largo - self.desde))
            self.dur = max(0.5, min(self.dur, largo - self.desde))
        self.t0 = t0
        self.indice = i
        self.transicion = d.get("transicion") or (ROTACION[(i - 1) % len(ROTACION)] if i else "corte")
        self.texto = d.get("texto")
        self.volumen = float(d.get("volumen", 1.0))

    def filtro(self):
        if self.vh >= self.vw * 1.5:
            vf = f"scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H}"
        else:
            vf = (f"split[a][b];[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},gblur=sigma=40,"
                  f"eq=brightness=-0.2:saturation=1.1[bg];[b]scale={W - 60}:-2:flags=lanczos[fg];"
                  f"[bg][fg]overlay=(W-w)/2:(H-h)/2-40")
        return vf + ",eq=contrast=1.05:saturation=1.1:gamma=0.98,unsharp=5:5:0.45,fps=30,format=rgb24"


def cuadros_de_escenas(escenas, silencioso=False):
    """Genera los cuadros base (ndarray HxWx3) de todas las escenas, uno atrás del otro."""
    for e in escenas:
        n = int(round(e.dur * FPS))
        if e.foto:
            yield from cuadros_foto(e, n)
            continue
        p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", str(e.desde), "-t", f"{e.dur + 0.2:.3f}", "-i", e.archivo,
                              "-an", "-filter_complex", f"[0:v]{e.filtro()}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                             stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        ultimo = np.zeros((H, W, 3), np.uint8)
        tam = W * H * 3
        try:
            for _ in range(n):
                datos = p.stdout.read(tam)
                if len(datos) == tam:
                    ultimo = np.frombuffer(datos, np.uint8).reshape(H, W, 3)
                yield ultimo
        finally:
            p.stdout.close()
            p.kill()
            p.wait()


def cuadros_foto(e, n):
    """Foto con Ken Burns (zoom y paneo suave). Verticales a pantalla completa; las demás en tarjeta."""
    im = Image.open(e.archivo).convert("RGB")
    sentido = 1 if e.indice % 2 == 0 else -1
    vertical = im.height >= im.width * 1.4
    if vertical:
        r = max(W * 1.18 / im.width, H * 1.18 / im.height)
        grande = im.resize((round(im.width * r), round(im.height * r)), Image.LANCZOS)
        for i in range(n):
            p = in_out_cubic(i / max(1, n - 1))
            z = 1.0 + 0.12 * (p if sentido > 0 else 1 - p)
            cw, ch = grande.width / (1.18 * z), grande.height / (1.18 * z)
            cx = grande.width / 2 + sentido * (p - 0.5) * (grande.width - cw) * 0.8
            cy = grande.height / 2
            box = (cx - cw / 2, cy - ch / 2, cx + cw / 2, cy + ch / 2)
            yield np.asarray(grande.resize((W, H), Image.BILINEAR, box=box))
        return
    # fondo desenfocado + tarjeta con bordes redondeados y sombra
    r = max(W / im.width, H / im.height)
    fondo = im.resize((round(im.width * r), round(im.height * r)), Image.BILINEAR)
    fondo = fondo.crop(((fondo.width - W) // 2, (fondo.height - H) // 2, (fondo.width - W) // 2 + W, (fondo.height - H) // 2 + H))
    fondo = Image.blend(fondo.filter(ImageFilter.GaussianBlur(45)), Image.new("RGB", (W, H), (10, 10, 14)), 0.35)
    tw = W - 70
    th = min(int(tw * im.height / im.width), 1250)
    r2 = max(tw * 1.12 / im.width, th * 1.12 / im.height)
    grande = im.resize((round(im.width * r2), round(im.height * r2)), Image.LANCZOS)
    mascara = Image.new("L", (tw, th), 0)
    ImageDraw.Draw(mascara).rounded_rectangle((0, 0, tw - 1, th - 1), radius=38, fill=255)
    marco = Image.new("RGBA", (tw + 120, th + 120), (0, 0, 0, 0))
    marco.paste(Image.new("RGBA", (tw, th), (0, 0, 0, 170)), (60, 76), mascara)
    marco = marco.filter(ImageFilter.GaussianBlur(26))
    base = fondo.convert("RGBA")
    base.alpha_composite(marco, ((W - tw) // 2 - 60, (H - th) // 2 - 100))
    base = base.convert("RGB")
    for i in range(n):
        p = in_out_cubic(i / max(1, n - 1))
        z = 1.0 + 0.1 * (p if sentido > 0 else 1 - p)
        cw, ch = grande.width / (1.12 * z), grande.height / (1.12 * z)
        cx = grande.width / 2 + sentido * (p - 0.5) * (grande.width - cw) * 0.7
        cy = grande.height / 2
        recorte = grande.resize((tw, th), Image.BILINEAR, box=(cx - cw / 2, cy - ch / 2, cx + cw / 2, cy + ch / 2))
        cuadro = base.copy()
        cuadro.paste(recorte, ((W - tw) // 2, (H - th) // 2 - 40), mascara)
        yield np.asarray(cuadro)


# ------------------------------------------------------------------ la plantilla
class Plantilla:
    def __init__(self, categoria, titular, fecha, escenas, cortes_internos, palabras):
        self.escenas = escenas
        self.dur = sum(e.dur for e in escenas)
        self.total = self.dur + OUTRO
        # transiciones: (tiempo del corte, tipo)
        self.trans = [(e.t0, e.transicion) for e in escenas[1:]] + [(c, "golpe") for c in cortes_internos]
        self.trans.sort()
        self.palabras = palabras
        self.sfx = []
        self.categoria = categoria.upper()
        m = re.match(r"^([^:]{2,40}):\s*(.+)$", titular)
        self.localidad = m.group(1).strip() if m else ""
        self.titular = m.group(2).strip() if m else titular.strip()
        if self.titular:
            self.titular = self.titular[0].upper() + self.titular[1:]
        self.fecha = self._fecha_corta(fecha)
        self._armar_tiempos()
        self._sprites()

    @staticmethod
    def _fecha_corta(fecha):
        m = re.search(r"(\w+)\s+(\d{1,2}) de (\w+)", fecha or "")
        if not m:
            return ""
        dia, num, mes = m.groups()
        return f"{dia[:3].upper()} {num} {mes[:3].upper()}"

    # ---------------------------------------------------------------- tiempos
    def _armar_tiempos(self):
        D = self.dur
        self.t_tit = 1.0
        self.t_compacta = clamp(D * 0.33, 4.2, 8.0) if D > 6 else D + 10
        # carteles de escena
        self.carteles = []  # (t0, dur, escena, numero)
        num = 0
        for e in self.escenas:
            if e.texto:
                if e.texto.get("estilo", "capitulo") == "capitulo":
                    num += 1
                ini = e.t0 + (0.35 if e.indice else max(self.t_compacta + 0.3, 0.35))
                dur = min(e.dur - (ini - e.t0) - 0.25, 3.6 if e.texto.get("estilo") not in ("cita", "texto") else 4.6)
                if dur > 1.2:
                    self.carteles.append((ini, dur, e, num))
        self.n_carteles = num
        ocupado = [(t0, t0 + d) for t0, d, _, _ in self.carteles]
        hay_lugar_escena = any((c[2].texto or {}).get("estilo") == "lugar" for c in self.carteles)
        self.t_lugar = 2.0 if self.localidad and not hay_lugar_escena else None
        if self.t_lugar:
            ocupado.append((2.0, 5.6))

        def hueco(desde, dur):
            t = desde
            while t + dur < D - 0.5:
                choque = [b for a, b in ocupado if a < t + dur and b > t]
                if not choque:
                    return t
                t = max(choque) + 0.2
            return None

        self.popups = []
        if D >= 11:
            t = hueco(max(self.t_compacta + 1.0, D * 0.42), 3.8)
            if t is not None:
                self.popups.append(("nota", t, 3.8))
                ocupado.append((t, t + 3.8))
        if D >= 17:
            t = hueco(max(D * 0.7, (self.popups[-1][1] + 4.5) if self.popups else 0), 3.4)
            if t is not None:
                self.popups.append(("seguir", t, 3.4))
        # sonidos
        self.sfx += [(0.0, "whoosh", 0.55), (0.55, "golpe", 0.5), (0.85, "pop", 0.3), (self.t_tit, "whoosh2", 0.25)]
        if self.t_lugar:
            self.sfx.append((self.t_lugar + 0.3, "pop", 0.35))
        for c, tipo in self.trans:
            if tipo != "corte":
                self.sfx.append((c - 0.2, "whoosh2" if tipo in ("golpe", "glitch", "destello") else "whoosh", 0.3))
            if tipo in ("barrido", "zoom"):
                self.sfx.append((c, "golpe", 0.25))
        for t0, dur, e, _ in self.carteles:
            est = e.texto.get("estilo", "capitulo")
            self.sfx.append((t0, "whoosh2", 0.25))
            if est == "dato":
                self.sfx += [(t0 + 0.4 + k * 0.06, "tic", 0.5) for k in range(14)] + [(t0 + 1.3, "pop", 0.4)]
            elif est in ("cita", "texto"):
                self.sfx.append((t0 + 0.1, "pop", 0.35))
            elif est == "lugar":
                self.sfx.append((t0 + 0.3, "pop", 0.35))
        for k, t, d in self.popups:
            self.sfx.append((t, "whoosh", 0.3))
            if k == "seguir":
                self.sfx += [(t + 0.5, "ding", 0.45), (t + 1.6, "pop", 0.4)]
            else:
                self.sfx.append((t + 1.4, "pop", 0.4))
        self.sfx += [(D - 0.1, "whoosh", 0.5), (D + 0.35, "golpe", 0.55), (D + 0.9, "ding", 0.35)]

    # --------------------------------------------------------------- sprites
    def _sprites(self):
        lg = Image.open(LOGO).convert("RGBA")
        lg_chico = lg.resize((172, round(lg.height * 172 / lg.width)), Image.LANCZOS)
        self.logo = sombra(lg_chico, 14, 140, 8, 30)
        self.logo_grande = sombra(lg.resize((420, round(lg.height * 420 / lg.width)), Image.LANCZOS), 30, 170, 16, 60)
        self.destello = self._destellos(lg_chico)

        # degradés arriba y abajo + viñeta
        y = np.arange(H, dtype=np.float32)[:, None]
        arriba = np.clip(1 - y / 430, 0, 1) ** 1.6 * 175
        abajo = np.clip((y - 1180) / 740, 0, 1) ** 1.4 * 215
        xx = (np.arange(W, dtype=np.float32)[None, :] - W / 2) / (W / 2)
        yy = (y - H / 2) / (H / 2)
        vin = np.clip((xx ** 2 + yy ** 2 - 0.55), 0, 1) * 90
        g = np.zeros((H, W, 4), np.uint8)
        g[..., 3] = np.maximum(np.broadcast_to(np.maximum(arriba, abajo), (H, W)), vin).astype(np.uint8)
        self.capa_fija = Image.fromarray(g, "RGBA")

        # luz cálida para la transición "luz"
        r = np.sqrt(((np.arange(W)[None, :] - W * 0.75) / W) ** 2 + ((np.arange(H)[:, None] - H * 0.3) / H) ** 2)
        self.luz = np.stack([np.clip(1.25 - r * 1.1, 0, 1) * 255, np.clip(1.0 - r * 1.4, 0, 1) * 160,
                             np.clip(0.7 - r * 1.6, 0, 1) * 70], -1).astype(np.float32)

        # cabecera
        self.chip_cat = pildora(self.categoria, fuente(34), ROJO, padx=34, alto=64)
        self.punto = Image.new("RGBA", (40, 40), (0, 0, 0, 0))
        ImageDraw.Draw(self.punto).ellipse((8, 8, 32, 32), fill=AMARILLO)
        self.chip_fecha = None
        if self.fecha:
            self.chip_fecha = pildora(self.fecha, fuente(26, "bold"), (255, 255, 255, 40), padx=22, alto=50)
            ImageDraw.Draw(self.chip_fecha).rounded_rectangle((0, 0, self.chip_fecha.width - 1, 49), radius=25,
                                                              outline=(255, 255, 255, 120), width=2)

        # titular palabra por palabra
        ft = fuente(64)
        lineas = envolver(self.titular, ft, W - 160)
        while len(lineas) > 4 and ft.size > 44:
            ft = fuente(ft.size - 4)
            lineas = envolver(self.titular, ft, W - 160)
        self.ft, self.lineas = ft, lineas[:5]
        d = ImageDraw.Draw(Image.new("RGB", (1, 1)))
        self.alto_linea = int(ft.size * 1.22)
        esp = d.textlength(" ", font=ft)
        candidatas = [(len(re.sub(r"\W", "", p)) + (6 if re.search(r"\d", p) else 0), i, j)
                      for i, ln in enumerate(self.lineas) for j, p in enumerate(ln)]
        self.clave = max(candidatas)[1:] if candidatas else None
        self.palabras_tit = []
        orden = 0
        for i, ln in enumerate(self.lineas):
            x = 0
            for j, p in enumerate(ln):
                ancho = d.textbbox((0, 0), p, font=ft)[2]
                es_clave = (i, j) == self.clave
                blanca = texto_con_sombra(p, ft, BLANCO, 190, 14)
                oscura = Image.new("RGBA", blanca.size, (0, 0, 0, 0))
                ImageDraw.Draw(oscura).text((14, 14), p, font=ft, fill=OSCURO)
                self.palabras_tit.append(dict(b=blanca, o=oscura, x=x, y=i * self.alto_linea, orden=orden,
                                              clave=es_clave, ancho=ancho))
                x += ancho + esp
                orden += 1
        self.n_palabras = orden
        self.alto_tit = len(self.lineas) * self.alto_linea
        self.y_tit = 1590 - self.alto_tit

        # zócalo
        fz = fuente(34)
        txt = f"   {self.localidad.upper() + ' · ' if self.localidad else ''}{self.titular}   •   NOTICIASALCORTAYZONA.COM   •"
        bb = d.textbbox((0, 0), txt, font=fz)
        self.tira = Image.new("RGBA", (bb[2] + 40, 74), (0, 0, 0, 0))
        ImageDraw.Draw(self.tira).text((0, 16), txt, font=fz, fill=BLANCO)
        self.etiqueta_zocalo = pildora("ÚLTIMAS", fuente(30), AMARILLO, OSCURO, padx=24, alto=74, radio=0)

        # ubicación
        self.pin = icono_pin(84)
        self.sub_lugar = pildora("ARGENTINA" if str(self.categoria).lower() in ("nación", "nacion", "nacional", "internacional") else "SANTA FE · ARGENTINA", fuente(22, "bold"), ROJO, BLANCO, padx=18, alto=40)
        self.chips_lugar = {}

        # popups
        self.tarjeta_nota = self._tarjeta_nota()
        self.tarjeta_seguir, self.boton_seguir_pos = self._tarjeta_seguir()
        self.campana = icono_campana(78)
        self.mas = icono_mas(40, BLANCO)
        self.tilde = icono_tilde(42, OSCURO)
        self.ondas = Anillos(BLANCO, 5, 260, 6)
        self.ondas_am = Anillos(AMARILLO, 7, 620, 10)

        # carteles por escena (pre-armados)
        self.sprites_cartel = {}
        for t0, dur, e, num in self.carteles:
            self.sprites_cartel[id(e)] = self._preparar_cartel(e.texto, num)

        # cierre
        self.fin_web = pildora("noticiasalcortayzona.com", fuente(42), AMARILLO, OSCURO, padx=40, alto=92)
        self.fin_ig = pildora("@noticias.alcorta", fuente(40), (255, 255, 255, 30), BLANCO, padx=36, alto=84)
        ImageDraw.Draw(self.fin_ig).rounded_rectangle((0, 0, self.fin_ig.width - 1, 83), radius=42,
                                                      outline=(255, 255, 255, 170), width=3)
        self.fin_boton = pildora("SEGUIR", fuente(38), ROJO, BLANCO, padx=56, alto=86)
        self.fin_txt = texto_con_sombra("Nota completa y audio en", fuente(38, "bold"), (235, 235, 240), 160, 10)
        rng = np.random.default_rng(3)
        self.particulas = [(rng.uniform(0, 2 * math.pi), rng.uniform(260, 620), rng.uniform(5, 13),
                            AMARILLO if rng.random() < 0.6 else BLANCO) for _ in range(46)]

        # subtítulos: grupos de hasta 3 palabras, cortando en pausas y puntuación
        self.grupos, g = [], []
        for w in self.palabras:
            if g and (len(g) == 3 or w["s"] - g[-1]["e"] > 0.55 or re.search(r"[.?!,;]$", g[-1]["w"])):
                self.grupos.append(g)
                g = []
            g.append(w)
        if g:
            self.grupos.append(g)
        self.fs = fuente(70)
        self.cache_sub = {}

    def _destellos(self, lg):
        a = np.array(lg.getchannel("A"), np.float32) / 255
        h, w = a.shape
        yy, xx = np.mgrid[0:h, 0:w]
        out = []
        for k in range(14):
            pos = -0.4 + k / 13 * 1.8
            banda = np.exp(-(((xx / w + yy / h * 0.5) / 1.5 - pos) / 0.07) ** 2) * a * 0.85
            im = np.zeros((h, w, 4), np.uint8)
            im[..., :3] = 255
            im[..., 3] = (banda * 255).astype(np.uint8)
            out.append(sombra(Image.fromarray(im, "RGBA"), 1, 0, 0, 30))
        return out

    def _vidrio(self, tw, th):
        im = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((0, 0, tw - 1, th - 1), radius=36, fill=(18, 18, 26, 218), outline=(255, 255, 255, 70), width=2)
        # brillo superior
        brillo = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
        ImageDraw.Draw(brillo).rounded_rectangle((2, 2, tw - 3, th // 2), radius=34, fill=(255, 255, 255, 14))
        im.alpha_composite(brillo)
        return im, d

    def _tarjeta_nota(self):
        im, d = self._vidrio(820, 250)
        d.rounded_rectangle((0, 0, 14, 249), radius=7, fill=ROJO)
        d.text((48, 36), "LEÉ LA NOTA COMPLETA", font=fuente(26, "bold"), fill=(255, 255, 255, 170))
        d.text((48, 74), "y escuchá el audio en", font=fuente(38), fill=BLANCO)
        bt = pildora("noticiasalcortayzona.com", fuente(34), AMARILLO, OSCURO, padx=30, alto=76)
        bt2 = Image.new("RGBA", (bt.width + 70, 76), (0, 0, 0, 0))
        ImageDraw.Draw(bt2).rounded_rectangle((0, 0, bt2.width - 1, 75), radius=38, fill=AMARILLO)
        bt2.alpha_composite(bt, (0, 0))
        bt2.alpha_composite(icono_flecha(44), (bt.width + 4, 16))
        im.alpha_composite(bt2, (48, 146))
        self.boton_nota = (48 + bt2.width - 50 + 50, 146 + 38 + 50)
        return sombra(im, 26, 170, 14, 50)

    def _tarjeta_seguir(self):
        im, d = self._vidrio(820, 190)
        d.text((150, 44), "SEGUINOS", font=fuente(26, "bold"), fill=(255, 255, 255, 170))
        d.text((150, 82), "@noticias.alcorta", font=fuente(46), fill=BLANCO)
        return sombra(im, 26, 170, 14, 50), (820 - 120 + 50, 190 // 2 + 50)

    def _preparar_cartel(self, tx, num):
        est = tx.get("estilo", "capitulo")
        s = {"estilo": est}
        if est == "capitulo":
            s["num"] = pildora(f"{num:02d}", fuente(40), ROJO, BLANCO, padx=20, alto=78, radio=12)
            titulo = tx.get("titulo", "").upper()
            ftc = fuente(58)
            while ImageDraw.Draw(Image.new("RGB", (1, 1))).textlength(titulo, font=ftc) > W - 260 and ftc.size > 36:
                ftc = fuente(ftc.size - 3)
            s["tit"] = texto_con_sombra(titulo, ftc, BLANCO, 200, 16)
            dd = ImageDraw.Draw(Image.new("RGB", (1, 1)))
            s["letras"] = []
            for i, ch in enumerate(titulo):
                if ch.strip():
                    s["letras"].append((texto_con_sombra(ch, ftc, BLANCO, 200, 16), dd.textlength(titulo[:i], font=ftc)))
            s["ancho_tit"] = dd.textlength(titulo, font=ftc)
            s["alto_tit"] = ftc.size
            s["sub"] = texto_con_sombra(tx["subtitulo"], fuente(34, "bold"), (255, 236, 160), 200, 12) if tx.get("subtitulo") else None
            s["total"] = pildora(f"{num:02d} / {self.n_carteles:02d}", fuente(22, "bold"), (255, 255, 255, 40), padx=14, alto=36)
        elif est == "dato":
            valor = str(tx.get("valor", ""))
            s["valor"] = valor
            s["fv"] = fuente(150)
            s["pre"], s["suf"] = tx.get("prefijo", ""), tx.get("sufijo", "")
            s["etq"] = pildora(tx.get("etiqueta", "").upper(), fuente(38), (12, 12, 16, 225), BLANCO, padx=30, alto=74)
            s["cache"] = {}
        elif est in ("cita", "texto"):  # "texto": el mismo cartel, sin comillas (dato de la nota, no una frase de alguien)
            s["comilla"] = texto_con_sombra("«", fuente(220, "serif"), AMARILLO, 160, 10) if est == "cita" else None
            s["ft"] = fuente(54)
            lineas = envolver(tx.get("texto", ""), s["ft"], W - 220)
            while len(lineas) > 4 and s["ft"].size > 42:
                s["ft"] = fuente(s["ft"].size - 4)
                lineas = envolver(tx.get("texto", ""), s["ft"], W - 220)
            s["lineas"] = [" ".join(l) for l in lineas][:4 if est == "cita" else 5]
            s["autor"] = pildora("— " + tx.get("autor", "").upper(), fuente(28), ROJO, BLANCO, padx=22, alto=56, radio=10) if tx.get("autor") else None
            s["cache"] = {}
        elif est == "lugar":
            s["chip"] = self._chip_lugar(tx.get("texto", self.localidad or ""))
        return s

    def _chip_lugar(self, texto):
        if texto not in self.chips_lugar:
            self.chips_lugar[texto] = pildora(texto.upper(), fuente(40), (255, 255, 255, 235), OSCURO, padx=36, alto=84)
        return self.chips_lugar[texto]

    # -------------------------------------------------------------- por cuadro
    def efecto_video(self, t, frame):
        """Zoom de entrada, transiciones entre tomas y respiración tipo Ken Burns."""
        z, flash, split, latigo, glitch, luz = 1.0, 0.0, 0, 0.0, 0.0, 0.0
        z *= 1 + 0.14 * (1 - out_expo(prog(t, 0, 1.1)))
        zoom_blur = 0.0
        for c, tipo in self.trans:
            dt = t - c
            if not (-TRANS_D <= dt < 0.5):
                continue
            if tipo == "golpe" or tipo == "destello":
                if dt >= 0:
                    z *= 1 + 0.07 * (1 - out_cubic(clamp(dt / 0.45)))
                    flash = max(flash, (0.6 if tipo == "destello" else 0.45) * (1 - clamp(dt / 0.16)))
                    split = max(split, int(14 * (1 - clamp(dt / 0.2))))
            elif tipo == "latigo" and dt < TRANS_D:
                latigo = -in_cubic(clamp(1 + dt / TRANS_D)) if dt < 0 else (1 - out_cubic(clamp(dt / TRANS_D)))
            elif tipo == "zoom" and dt < TRANS_D:
                if dt < 0:
                    q = in_cubic(clamp(1 + dt / TRANS_D))
                    z *= 1 + 0.6 * q
                else:
                    q = 1 - out_cubic(clamp(dt / TRANS_D))
                    z *= 1 + 0.45 * q
                zoom_blur = max(zoom_blur, q)
            elif tipo == "glitch" and abs(dt) < 0.2:
                glitch = max(glitch, 1 - abs(dt) / 0.2)
            elif tipo == "luz" and abs(dt) < 0.4:
                luz = max(luz, 1 - abs(dt) / 0.4)
                if dt >= 0:
                    z *= 1 + 0.04 * (1 - out_cubic(clamp(dt / 0.4)))
        z *= 1 + 0.025 * (0.5 - 0.5 * math.cos(2 * math.pi * min(t, self.dur) / 14))
        im = frame
        if z > 1.001:
            src = Image.fromarray(frame)

            def acercar(zz):
                cw, ch = W / zz, H / zz
                x0, y0 = (W - cw) / 2, (H - ch) / 2
                return np.asarray(src.resize((W, H), Image.BILINEAR, box=(x0, y0, x0 + cw, y0 + ch)), np.float32)

            if zoom_blur > 0.15:
                im = ((acercar(z) + acercar(z * (1 + 0.05 * zoom_blur)) + acercar(z * (1 + 0.1 * zoom_blur))) / 3).astype(np.uint8)
            else:
                im = acercar(z).astype(np.uint8)
        if abs(latigo) > 0.002:
            despl = int(latigo * W * 0.85)
            acc = np.zeros((H, W, 3), np.float32)
            pasos = 8
            for k in range(pasos):
                acc += np.roll(im, despl + int((k - pasos / 2) * 0.05 * W * abs(latigo) * 2), axis=1)
            im = (acc / pasos).astype(np.uint8)
        if glitch > 0:
            im = im.copy()
            rng = np.random.default_rng(int(t * 1000))
            for _ in range(int(9 * glitch)):
                y0 = int(rng.integers(0, H - 40))
                alto = int(rng.integers(20, 160))
                im[y0:y0 + alto] = np.roll(im[y0:y0 + alto], int(rng.integers(-120, 120) * glitch), axis=1)
            split = max(split, int(22 * glitch))
        if split:
            im = im.copy()
            im[:, split:, 0] = im[:, :-split, 0]
            im[:, :-split, 2] = im[:, split:, 2]
        if luz > 0.01:
            f = im.astype(np.float32)
            capa = self.luz * (luz ** 1.4) * 1.1
            im = (255 - (255 - f) * (255 - capa) / 255).astype(np.uint8)  # mezcla "screen"
        if flash > 0.01:
            im = (im.astype(np.float32) * (1 - flash) + 255 * flash).astype(np.uint8)
        return im

    def capa(self, t):
        L = self.capa_fija.copy()
        self._barridos(L, t)
        self._stinger(L, t)
        self._cabecera(L, t)
        self._titular(L, t)
        if self.t_lugar:
            self._lugar(L, t, self.t_lugar, 3.6, self._chip_lugar(self.localidad))
        for t0, dur, e, num in self.carteles:
            if t0 <= t <= t0 + dur:
                self._cartel(L, t, t0, dur, self.sprites_cartel[id(e)])
        for k, t0, d in self.popups:
            (self._popup_nota if k == "nota" else self._popup_seguir)(L, t, t0, d)
        self._subtitulos(L, t)
        self._progreso(L, t)
        return L

    def _franjas(self, L, p, colores=((OSCURO, 0.0), (ROJO, 0.08), (AMARILLO, 0.16))):
        d = ImageDraw.Draw(L)
        for col, ret in colores:
            q = clamp((p - ret) / (1 - 0.16))
            x = -1700 + 3600 * in_out_cubic(q)
            d.polygon([(x, 0), (x + 1100, 0), (x + 580, H), (x - 520, H)], fill=col + (255,))

    def _stinger(self, L, t):
        if t > 1.05:
            return
        d = ImageDraw.Draw(L)
        inc = 560
        # de abajo hacia arriba: amarillo (sale último), rojo, oscuro (sale primero)
        for col, ini in ((AMARILLO, 0.42), (ROJO, 0.30), (OSCURO, 0.18)):
            q = in_out_cubic(prog(t, ini, 0.5))
            borde = -inc + (W + 2 * inc) * q  # borde izquierdo inclinado que barre hacia la derecha
            if borde < W + inc:
                d.polygon([(borde + inc, 0), (W + 10, 0), (W + 10, H), (borde, H)], fill=col + (255,))
        # el logo estalla en el centro y se va
        q = prog(t, 0.0, 0.32)
        if t < 0.62:
            pegar(L, self.logo_grande, W / 2, H / 2 - 60, escala=0.35 + 0.65 * out_back(q, 2.2),
                  alpha=1 - prog(t, 0.42, 0.2), rot=-8 * (1 - out_cubic(q)))
            for j in range(2):
                qq = prog(t, 0.08 + j * 0.1, 0.5)
                if 0 < qq < 1:
                    pegar(L, self.ondas_am(150 + 380 * out_cubic(qq)), W / 2, H / 2 - 60, alpha=(1 - qq) * 0.9)

    def _barridos(self, L, t):
        for c, tipo in self.trans:
            if tipo == "barrido" and -0.42 <= t - c <= 0.42:
                self._franjas(L, (t - c + 0.42) / 0.84, ((ROJO, 0.0), (AMARILLO, 0.08), (OSCURO, 0.16)))

    def _cabecera(self, L, t):
        p = prog(t, 0.5, 0.75)
        if p > 0:
            y = -160 + 205 * out_bounce(p)
            pegar(L, self.logo, 50, y, ancla=(0, 0))
            for base in (1.35, None):
                k = int((t - 1.35) * FPS) if base else (int(((t - 1.35) % 6.0) * FPS) if t > 7 else -1)
                if 0 <= k < len(self.destello):
                    pegar(L, self.destello[k], 50, y, ancla=(0, 0))
        p = out_expo(prog(t, 0.85, 0.55))
        if p > 0:
            chip = self.chip_cat.crop((0, 0, max(1, int(self.chip_cat.width * p)), self.chip_cat.height))
            pegar(L, chip, 242, 104, ancla=(0, 0))
            if p > 0.95:
                lat = 0.5 + 0.5 * math.sin(t * 2 * math.pi * 0.9)
                pegar(L, self.punto, 242 + self.chip_cat.width + 24, 136, escala=0.75 + 0.35 * lat, alpha=0.6 + 0.4 * lat)
        if self.chip_fecha:
            p = prog(t, 1.15, 0.5)
            if p > 0:
                pegar(L, self.chip_fecha, 242, 186 + 30 * (1 - out_cubic(p)), alpha=p, ancla=(0, 0))

    def _titular(self, L, t):
        x0 = 80
        if t < self.t_compacta:
            y0 = self.y_tit
            p = out_expo(prog(t, self.t_tit, 0.5))
            salida = prog(t, self.t_compacta - 0.45, 0.45)
            if p > 0:
                alto = max(12, self.alto_tit * p) * (1 - salida)
                ImageDraw.Draw(L).rounded_rectangle((44, y0 + 18, 56, y0 + 18 + max(12, alto)), radius=6, fill=ROJO)
            t_marca = self.t_tit + 0.35 + self.n_palabras * 0.075
            for w in self.palabras_tit:
                q = prog(t, self.t_tit + 0.25 + w["orden"] * 0.075, 0.42)
                if q <= 0:
                    continue
                dy = 60 * (1 - out_back(q, 1.4)) - 120 * in_out_cubic(salida)
                a = clamp(q * 1.6) * (1 - salida)
                spr = w["b"]
                if w["clave"]:
                    m = out_expo(prog(t, t_marca, 0.45))
                    if m > 0:
                        ImageDraw.Draw(L).rounded_rectangle(
                            (x0 + w["x"] - 12, y0 + w["y"] + 8 + dy, x0 + w["x"] - 12 + (w["ancho"] + 26) * m,
                             y0 + w["y"] + self.alto_linea + 6 + dy), radius=10, fill=AMARILLO + (int(255 * (1 - salida)),))
                        if m > 0.55:
                            spr = w["o"]
                pegar(L, spr, x0 + w["x"] - 14, y0 + w["y"] - 6 + dy, alpha=a, ancla=(0, 0))
        p = prog(t, self.t_compacta, 0.5)
        if p > 0 and t < self.dur:
            y = 1586 + 140 * (1 - out_expo(p))
            d = ImageDraw.Draw(L)
            d.rectangle((0, y, W, y + 74), fill=(10, 10, 14, 225))
            d.rectangle((0, y, W, y + 4), fill=ROJO + (255,))
            off = int((t - self.t_compacta) * 120) % self.tira.width
            franja = Image.new("RGBA", (W, 74), (0, 0, 0, 0))
            franja.alpha_composite(self.tira.crop((off, 0, min(off + W, self.tira.width), 74)), (0, 0))
            if self.tira.width - off < W:
                franja.alpha_composite(self.tira.crop((0, 0, W - (self.tira.width - off), 74)), (self.tira.width - off, 0))
            pegar(L, franja, 0, y + 2, ancla=(0, 0))
            pegar(L, self.etiqueta_zocalo, 0, y + 2, ancla=(0, 0))

    def _lugar(self, L, t, t0, dur, chip):
        if not (t0 <= t <= t0 + dur):
            return
        cx, cy = 130, 470
        pe, ps = ventana(t, t0, dur, 0.6, 0.35)
        for k in range(3):
            q = prog(t, t0 + 0.45 + k * 0.32, 1.1)
            if 0 < q < 1:
                pegar(L, self.ondas(20 + 90 * out_cubic(q)), cx, cy + 50, alpha=(1 - q) * 0.8 * (1 - ps))
        pegar(L, self.pin, cx, cy - 260 + 260 * out_bounce(pe), alpha=1 - ps, escala=1 - 0.3 * ps)
        q = out_back(prog(t, t0 + 0.4, 0.5), 1.6)
        if q > 0:
            corte = chip.crop((0, 0, max(1, int(chip.width * clamp(q))), chip.height))
            pegar(L, corte, cx + 62, cy - 42, alpha=1 - ps, ancla=(0, 0))
            q2 = prog(t, t0 + 0.75, 0.4)
            pegar(L, self.sub_lugar, cx + 80, cy + 56 + 14 * (1 - out_cubic(q2)), alpha=q2 * (1 - ps), ancla=(0, 0))

    def _cartel(self, L, t, t0, dur, s):
        est = s["estilo"]
        if est == "lugar":
            return self._lugar(L, t, t0, dur, s["chip"])
        pe, ps = ventana(t, t0, dur, 0.55, 0.4)
        if est == "capitulo":
            x, y = 70, 330
            xt = x + s["num"].width + 22
            sal = in_out_cubic(ps)
            d = ImageDraw.Draw(L)
            # placa inclinada que barre de izquierda a derecha (y se va hacia la derecha)
            ent = out_expo(prog(t, t0, 0.5))
            alto_p = s["alto_tit"] + 44 + (52 if s["sub"] else 0)
            x_ini = x - 30 + (s["ancho_tit"] + xt - x + 90) * sal
            x_fin = x - 30 + (s["ancho_tit"] + xt - x + 90) * ent
            if x_fin > x_ini + 2:
                inc = 26
                d.polygon([(x_ini + inc, y - 22), (x_fin + inc, y - 22), (x_fin, y - 22 + alto_p), (x_ini, y - 22 + alto_p)],
                          fill=(12, 12, 18, 200))
                borde = min(x_fin, x_ini + 14)
                d.polygon([(x_fin + inc - 10, y - 22), (x_fin + inc, y - 22), (x_fin, y - 22 + alto_p), (x_fin - 10, y - 22 + alto_p)],
                          fill=ROJO + (255,))
            # número que gira y rebota
            q = out_elastic(prog(t, t0 + 0.1, 0.7))
            pegar(L, s["num"], x + s["num"].width / 2, y + 8 + s["num"].height / 2 - 18, escala=max(0.01, q) * (1 - 0.6 * sal),
                  rot=(1 - clamp(q)) * 90, alpha=1 - ps)
            # letras en cascada
            nlet = len(s["letras"])
            for i, (spr, dx) in enumerate(s["letras"]):
                qe = prog(t, t0 + 0.22 + i * 0.022, 0.38)
                qs = prog(t, t0 + dur - 0.42 + i * 0.012, 0.3)
                if qe <= 0 or qs >= 1:
                    continue
                dy = 46 * (1 - out_back(qe, 2.2)) - 60 * in_cubic(qs)
                rot = 18 * (1 - out_cubic(qe))
                pegar(L, spr, xt + dx - 16, y - 34 + dy, alpha=clamp(qe * 2) * (1 - qs), rot=rot, ancla=(0, 0))
            # subrayado amarillo que barre
            u = out_expo(prog(t, t0 + 0.3 + nlet * 0.022, 0.5))
            if u > 0 and sal < 1:
                ya = y + s["alto_tit"] - 2
                ini = xt + s["ancho_tit"] * sal
                fin = max(ini + 1, xt + s["ancho_tit"] * u)
                d.rounded_rectangle((ini, ya, fin, ya + 8), radius=4, fill=AMARILLO + (255,))
            if s["sub"]:
                q2 = out_cubic(prog(t, t0 + 0.6 + nlet * 0.022, 0.45))
                pegar(L, s["sub"], xt - 12 - 40 * (1 - q2), y + s["alto_tit"] + 4, alpha=q2 * (1 - ps), ancla=(0, 0))
        elif est == "dato":
            cx, cy = W / 2, 640
            esc = out_back(pe, 1.6) * (1 - 0.2 * ps)
            a = clamp(pe * 2) * (1 - ps)
            cuenta = out_cubic(prog(t, t0 + 0.35, 1.0))
            texto = self._contar(s["valor"], cuenta)
            k = texto
            if k not in s["cache"]:
                s["cache"][k] = texto_con_sombra(s["pre"] + texto + s["suf"], s["fv"], AMARILLO, 200, 20)
            spr = s["cache"][k]
            # anillo que se dibuja
            r = max(spr.width, spr.height) / 2 + 40
            arco = out_expo(prog(t, t0 + 0.2, 1.1))
            d = ImageDraw.Draw(L)
            rr = r * esc
            if arco > 0 and a > 0.05:
                d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=(10, 10, 14, int(205 * a)))
                d.arc((cx - rr, cy - rr, cx + rr, cy + rr), -90, -90 + 360 * arco, fill=ROJO + (int(255 * a),), width=12)
                ang = math.radians(-90 + 360 * arco)
                px, py = cx + rr * math.cos(ang), cy + rr * math.sin(ang)
                d.ellipse((px - 13, py - 13, px + 13, py + 13), fill=AMARILLO + (int(255 * a),))
            salto = 1 + 0.16 * math.sin(math.pi * prog(t, t0 + 1.35, 0.25))
            qb = prog(t, t0 + 1.35, 0.8)
            if 0 < qb < 1:
                pegar(L, self.ondas_am(rr + 160 * out_cubic(qb)), cx, cy, alpha=(1 - qb) * a)
                for ang, dist, tam, col in self.particulas[:28]:
                    r2 = rr + (dist - 200) * 0.6 * out_expo(qb)
                    px, py = cx + math.cos(ang) * r2, cy + math.sin(ang) * r2 + 60 * qb * qb
                    sz = tam * (1 - qb)
                    d.ellipse((px - sz, py - sz, px + sz, py + sz), fill=col + (int(255 * (1 - qb) * a),))
            pegar(L, spr, cx, cy, escala=max(0.01, esc) * salto, alpha=a)
            q = prog(t, t0 + 1.2, 0.5)
            pegar(L, s["etq"], cx, cy + rr + 56 + 30 * (1 - out_cubic(q)), escala=0.8 + 0.2 * out_back(q), alpha=q * (1 - ps))
        elif est in ("cita", "texto"):
            x, y = 80, 520 if est == "cita" else 330
            alto_com = 150 if s["comilla"] else 20
            a = 1 - ps
            total_l = len(s["lineas"])
            alto_c = alto_com + total_l * int(s["ft"].size * 1.25) + (96 if s["autor"] else 30 if est == "cita" else 62)
            qp = out_expo(prog(t, t0, 0.5))
            dd = ImageDraw.Draw(L)
            if qp > 0:
                ancho_c = (W - 2 * x + 60) * qp
                dd.rounded_rectangle((x - 40, y - 30, x - 40 + ancho_c, y - 30 + alto_c), radius=34,
                                     fill=(12, 12, 18, int(185 * a)), outline=(255, 255, 255, int(60 * a)), width=2)
                dd.rounded_rectangle((x - 40, y - 30, x - 26, y - 30 + alto_c * out_cubic(prog(t, t0 + 0.2, 0.6))), radius=7,
                                     fill=ROJO + (int(255 * a),))
            if s["comilla"]:
                pegar(L, s["comilla"], x - 20, y - 60, escala=max(0.01, out_elastic(prog(t, t0, 0.8))), alpha=a,
                      rot=-10 * (1 - out_cubic(pe)), ancla=(0, 0))
            total = sum(len(l) for l in s["lineas"])
            n = int(total * prog(t, t0 + 0.35, min(2.2, 0.045 * total)))
            yy = y + alto_com
            for ln in s["lineas"]:
                vis = ln[:max(0, n)]
                n -= len(ln)
                if vis:
                    if vis not in s["cache"]:
                        s["cache"][vis] = texto_con_sombra(vis, s["ft"], BLANCO, 210, 14)
                    pegar(L, s["cache"][vis], x, yy, alpha=a, ancla=(0, 0))
                    if n < 0 and int(t * 3) % 2 == 0:  # cursor
                        cw = s["cache"][vis].width - 28
                        ImageDraw.Draw(L).rectangle((x + cw + 16, yy + 22, x + cw + 24, yy + 22 + s["ft"].size),
                                                    fill=AMARILLO + (int(255 * a),))
                yy += int(s["ft"].size * 1.25)
            if s["autor"]:
                q = prog(t, t0 + 0.35 + min(2.2, 0.045 * total) + 0.1, 0.4)
                pegar(L, s["autor"], x + 4 - 40 * (1 - out_cubic(q)), yy + 20, alpha=q * a, ancla=(0, 0))

    @staticmethod
    def _contar(valor, p):
        m = re.search(r"\d[\d.,]*", valor)
        if not m or p >= 1:
            return valor
        num_txt = m.group(0)
        limpio = num_txt.replace(".", "").replace(",", ".")
        try:
            objetivo = float(limpio)
        except ValueError:
            return valor
        dec = len(limpio.split(".")[1]) if "." in limpio else 0
        actual = objetivo * p
        if dec:
            s = f"{actual:,.{dec}f}".replace(",", "X").replace(".", ",").replace("X", ".")
        else:
            s = f"{int(actual):,}".replace(",", ".")
        return valor[:m.start()] + s + valor[m.end():]

    def _popup_nota(self, L, t, t0, dur):
        if not (t0 <= t <= t0 + dur):
            return
        pe, ps = ventana(t, t0, dur, 0.55, 0.4)
        x = W + 40 - (W + 40 - 90) * out_back(pe, 1.3) + W * in_out_cubic(ps)
        y = 760
        pegar(L, self.tarjeta_nota, x - 50, y - 50, ancla=(0, 0), rot=-4 * (1 - out_cubic(pe)))
        q = prog(t, t0 + 1.15, 0.9)
        if 0 < q < 1 and ps == 0:
            bx, by = x - 50 + self.boton_nota[0], y - 50 + self.boton_nota[1]
            pegar(L, self.ondas(20 + 100 * out_cubic(q)), bx, by, alpha=1 - q)
            ImageDraw.Draw(L).ellipse((bx - 26, by - 26, bx + 26, by + 26),
                                      fill=(255, 255, 255, int(170 * clamp(1 - abs(q - 0.25) / 0.75))))

    def _popup_seguir(self, L, t, t0, dur):
        if not (t0 <= t <= t0 + dur):
            return
        pe, ps = ventana(t, t0, dur, 0.6, 0.4)
        esc = out_elastic(pe) * (1 - 0.15 * ps)
        cx, cy = W / 2 - 40, 860
        pegar(L, self.tarjeta_seguir, cx, cy, escala=max(0.01, esc), alpha=clamp(pe * 2) * (1 - ps))
        if pe < 0.5 or ps > 0.6:
            return
        a = 1 - ps
        left = cx - self.tarjeta_seguir.width / 2
        sw = math.sin((t - t0) * 14) * 24 * math.exp(-(t - t0 - 0.4) * 1.6) if t > t0 + 0.4 else 0
        pegar(L, self.campana, left + 135, cy + 2, rot=sw, alpha=a)
        bx, by = left + self.boton_seguir_pos[0], cy
        m = out_back(prog(t, t0 + 1.6, 0.4), 2.2)
        col = tuple(int(ROJO[i] + (AMARILLO[i] - ROJO[i]) * clamp(m)) for i in range(3))
        r = 52 * (1 + 0.18 * math.sin(clamp(m) * math.pi))
        ImageDraw.Draw(L).ellipse((bx - r, by - r, bx + r, by + r), fill=col + (int(255 * a),))
        if m < 0.5:
            pegar(L, self.mas, bx, by, rot=90 * clamp(m * 2), alpha=a * (1 - clamp(m * 2)))
        else:
            pegar(L, self.tilde, bx, by, escala=clamp(m), alpha=a)
        q = prog(t, t0 + 1.6, 0.7)
        if 0 < q < 1:
            pegar(L, self.ondas_am(52 + 120 * out_cubic(q)), bx, by, alpha=(1 - q) * a)

    def _sub_sprite(self, gi, activa):
        k = (gi, activa)
        if k in self.cache_sub:
            return self.cache_sub[k]
        textos = [w["w"].strip().upper() for w in self.grupos[gi]]
        d = ImageDraw.Draw(Image.new("RGB", (1, 1)))
        esp, fs = 22, self.fs
        tot = sum(d.textlength(x, font=fs) for x in textos) + esp * (len(textos) - 1) + 60
        if tot > W - 80:
            fs = fuente(int(70 * (W - 80) / tot))
        anchos = [d.textlength(x, font=fs) for x in textos]
        im = Image.new("RGBA", (int(sum(anchos) + esp * (len(textos) - 1)) + 60, 130), (0, 0, 0, 0))
        dd = ImageDraw.Draw(im)
        x = 30
        for i, (tx, an) in enumerate(zip(textos, anchos)):
            if i == activa:
                dd.rounded_rectangle((x - 14, 14, x + an + 14, 116), radius=18, fill=AMARILLO)
                dd.text((x, 22), tx, font=fs, fill=OSCURO)
            else:
                dd.text((x, 22), tx, font=fs, fill=BLANCO, stroke_width=6, stroke_fill=(0, 0, 0))
            x += an + esp
        self.cache_sub[k] = im
        return im

    def _subtitulos(self, L, t):
        if not self.grupos or t >= self.dur:
            return
        y = 1020 if t < self.t_compacta else 1380
        for gi, g in enumerate(self.grupos):
            ini = g[0]["s"]
            fin = min(self.grupos[gi + 1][0]["s"] if gi + 1 < len(self.grupos) else 1e9, g[-1]["e"] + 0.6)
            if ini <= t < fin:
                activa = max([i for i, w in enumerate(g) if t >= w["s"]] or [0])
                pe = prog(t, ini, 0.16)
                salto = 1 + 0.06 * math.sin(math.pi * prog(t, g[activa]["s"], 0.18))
                pegar(L, self._sub_sprite(gi, activa), W / 2, y + 30 * (1 - out_back(pe, 2)),
                      escala=(0.85 + 0.15 * out_back(pe, 2.4)) * salto, alpha=clamp(pe * 2))
                return

    def _progreso(self, L, t):
        if t >= self.dur:
            return
        x = int(W * t / self.dur)
        d = ImageDraw.Draw(L)
        d.rectangle((0, 0, W, 9), fill=(255, 255, 255, 50))
        d.rectangle((0, 0, x, 9), fill=ROJO + (255,))
        d.ellipse((x - 11, -6, x + 11, 16), fill=AMARILLO + (255,))

    def cierre(self, t, fondos):
        u = t - self.dur
        base = fondos[min(len(fondos) - 1, int(out_cubic(prog(u, 0, 0.6)) * (len(fondos) - 1)))].convert("RGBA")
        L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        cx, cy = W / 2, 760
        if u < 0.5:
            self._franjas(L, prog(u, -0.1, 0.6), ((ROJO, 0.0), (AMARILLO, 0.08), (OSCURO, 0.16)))
        for j in range(3):
            q = prog(u, 0.3 + j * 0.15, 1.0)
            if 0 < q < 1:
                pegar(L, self.ondas_am(120 + 470 * out_cubic(q)), cx, cy, alpha=(1 - q) * 0.9)
        q = prog(u, 0.35, 1.4)
        if 0 < q < 1:
            d = ImageDraw.Draw(L)
            for ang, dist, tam, col in self.particulas:
                rr = dist * out_expo(q)
                px, py = cx + math.cos(ang) * rr, cy + math.sin(ang) * rr + 120 * q * q
                s = tam * (1 - q)
                d.ellipse((px - s, py - s, px + s, py + s), fill=col + (int(255 * (1 - q)),))
        pe = prog(u, 0.25, 0.7)
        if pe > 0:
            pegar(L, self.logo_grande, cx, cy, escala=0.3 + 0.7 * out_elastic(pe), rot=-12 * (1 - out_cubic(pe)))
        q = prog(u, 0.75, 0.45)
        if q > 0:
            pegar(L, self.fin_txt, cx, 1075 + 30 * (1 - out_cubic(q)), alpha=q)
        q = prog(u, 0.9, 0.5)
        if q > 0:
            pegar(L, self.fin_web, cx, 1165, escala=0.6 + 0.4 * out_back(q, 2), alpha=clamp(q * 2))
        q = prog(u, 1.15, 0.5)
        if q > 0:
            pegar(L, self.fin_ig, cx, 1300 + 40 * (1 - out_cubic(q)), alpha=q)
        q = prog(u, 1.4, 0.5)
        if q > 0:
            lat = 1 + 0.05 * math.sin(max(0, u - 1.9) * 9)
            pegar(L, self.fin_boton, cx, 1430, escala=(0.4 + 0.6 * out_elastic(q)) * lat, alpha=clamp(q * 3))
        base.alpha_composite(L)
        oscuro = prog(u, OUTRO - 0.25, 0.25)
        if oscuro > 0:
            base.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, int(255 * oscuro))))
        return base.convert("RGB")


# ------------------------------------------------------------------------ audio
def audio_de_escenas(escenas, tmp):
    """Une el sonido de cada toma (fotos = silencio), con mini fundidos para que no haya clics."""
    partes = []
    for i, e in enumerate(escenas):
        n = int(round(e.dur * FPS)) * SR // FPS
        x = np.zeros((n, 2), np.float32)
        if e.audio:
            ruta = os.path.join(tmp, f"a{i}.wav")
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", str(e.desde), "-t", f"{e.dur:.3f}", "-i", e.archivo,
                            "-vn", "-ac", "2", "-ar", str(SR), ruta], check=True)
            y = leer_wav_estereo(ruta)[:n]
            x[:len(y)] = y * e.volumen
        f = min(int(SR * 0.03), n // 4)
        if f:
            ramp = np.linspace(0, 1, f, dtype=np.float32)[:, None]
            x[:f] *= ramp
            x[-f:] *= ramp[::-1]
        partes.append(x)
    return np.concatenate(partes) if partes else np.zeros((SR, 2), np.float32)


def mezclar_audio(tmp, voz, plantilla, total, musica=None, modo="original"):
    n = int(SR * total) + SR
    pista = np.zeros(n)
    sonidos = {"whoosh": sfx_whoosh(0.55, True), "whoosh2": sfx_whoosh(0.4, False, 11), "pop": sfx_pop(),
               "ding": sfx_ding(), "golpe": sfx_golpe(), "tic": sfx_tic()}
    for t, tipo, vol in plantilla.sfx:
        x = sonidos[tipo] * vol
        i = int(max(0, t) * SR)
        j = min(n, i + len(x))
        if j > i:
            pista[i:j] += x[: j - i]
    ruta_sfx = os.path.join(tmp, "sfx.wav")
    escribir_wav(ruta_sfx, pista * 0.55)
    ruta_voz = os.path.join(tmp, "voz.wav")
    escribir_wav(ruta_voz, voz)
    salida = os.path.join(tmp, "audio.wav")
    D = plantilla.dur
    voz_f = (f"[0:a]aresample={SR},loudnorm=I=-14:TP=-1.5:LRA=11,apad,atrim=0:{total:.3f},"
             f"afade=t=out:st={max(0, D - 0.3):.3f}:d=0.9")
    entradas = ["-i", ruta_voz, "-i", ruta_sfx]
    if musica and os.path.exists(musica) and modo in ("mezcla", "musica", "original"):
        entradas += ["-stream_loop", "-1", "-i", musica]
        vol_m = 1.0 if modo == "musica" else 0.62
        filtro = (voz_f + ",asplit=2[v][vc];"
                  f"[2:a]aresample={SR},aformat=channel_layouts=stereo,atrim=0:{total:.3f},loudnorm=I=-16:TP=-2:LRA=9,volume={vol_m},"
                  f"afade=t=in:d=0.6,afade=t=out:st={max(0, total - 1.2):.3f}:d=1.2[m];"
                  "[m][vc]sidechaincompress=threshold=0.04:ratio=7:attack=25:release=450[md];"
                  f"[1:a]aresample={SR},aformat=channel_layouts=stereo[s];"
                  f"[v]{'volume=0' if modo == 'musica' else 'anull'}[v2];"
                  "[v2][md][s]amix=inputs=3:duration=first:normalize=0,alimiter=limit=0.95[o]")
    else:
        filtro = (voz_f + "[v];"
                  f"[1:a]aresample={SR},aformat=channel_layouts=stereo[s];"
                  "[v][s]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[o]")
    subprocess.run(["ffmpeg", "-y", "-v", "error", *entradas, "-filter_complex", filtro, "-map", "[o]",
                    "-ac", "2", "-ar", str(SR), "-t", f"{total:.3f}", salida], check=True)
    return salida, ruta_voz


# ------------------------------------------------------------------------ main
def render(escenas, cortes, cfg, salida, hasta=None, palabras=None, subtitulos=True):
    with tempfile.TemporaryDirectory() as tmp:
        voz = audio_de_escenas(escenas, tmp)
        if palabras is None:
            palabras = []
            if subtitulos and np.abs(voz).max() > 0.01:
                escribir_wav(os.path.join(tmp, "voz16.wav"), voz)
                palabras = transcribir_wav(os.path.join(tmp, "voz16.wav"))
        pl = Plantilla(cfg.get("categoria", "Noticias"), cfg.get("titular", ""), cfg.get("fecha", ""),
                       escenas, cortes, palabras)
        total = pl.total if not hasta else min(pl.total, hasta)
        print(f"Duración {pl.dur:.1f}s + cierre, escenas: {len(escenas)}, transiciones: {len(pl.trans)}, "
              f"carteles: {len(pl.carteles)}, popups: {[p[0] for p in pl.popups]}, palabras: {len(palabras)}")
        musica = cfg.get("musica")
        if musica == "auto":
            sys.path.insert(0, AQUI)
            import musica as compositor
            musica = os.path.join(tmp, "musica.wav")
            compositor.escribir(musica, compositor.componer(total + 0.1, pl.dur, len(cfg.get("titular", "")) % 3))
            print("Música: original, compuesta para este video")
        elif musica and not os.path.isabs(musica):
            musica = os.path.join(RAIZ, musica)
        audio, _ = mezclar_audio(tmp, voz, pl, total, musica, cfg.get("audio", "original"))
        escritor = subprocess.Popen(
            ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
             "-i", "-", "-i", audio, "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "medium",
             "-crf", "23", "-maxrate", "1300k", "-bufsize", "2600k", "-profile:v", "high", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k",
             "-shortest", "-movflags", "+faststart", salida], stdin=subprocess.PIPE)
        base = cuadros_de_escenas(escenas, silencioso=bool(hasta))
        ultimo, fondos = np.zeros((H, W, 3), np.uint8), None
        n_total = int(round(total * FPS))
        n_video = int(round(pl.dur * FPS))
        for i in range(n_total):
            t = i / FPS
            if i < n_video:
                ultimo = next(base, ultimo)
                im = Image.fromarray(pl.efecto_video(t, ultimo)).convert("RGBA")
                im.alpha_composite(pl.capa(t))
                cuadro = im.convert("RGB")
            else:
                if fondos is None:
                    b0 = Image.fromarray(ultimo)
                    fondos = [Image.blend(b0.filter(ImageFilter.GaussianBlur(r * 4)) if r else b0,
                                          Image.new("RGB", (W, H), (8, 8, 12)), 0.08 * r) for r in range(9)]
                cuadro = pl.cierre(t, fondos)
            escritor.stdin.write(cuadro.tobytes())
            if i % 150 == 0:
                print(f"  {t:5.1f}s / {total:.1f}s", flush=True)
        base.close()
        escritor.stdin.close()
        if escritor.wait() != 0:
            sys.exit("ffmpeg falló al codificar")
    print("OK", salida)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video", nargs="?")
    ap.add_argument("salida")
    ap.add_argument("--guion", help="JSON con las escenas (edición completa desde tomas crudas)")
    ap.add_argument("--categoria", default="Noticias")
    ap.add_argument("--titular", default="")
    ap.add_argument("--fecha", default="")
    ap.add_argument("--sin-subtitulos", action="store_true")
    ap.add_argument("--palabras", help="JSON con [{w,s,e}] en lugar de transcribir")
    ap.add_argument("--hasta", type=float, help="renderizar solo los primeros N segundos (prueba)")
    ap.add_argument("--musica", help='"auto" (música original compuesta para el video), una ruta, o "no"')
    a = ap.parse_args()
    palabras = json.load(open(a.palabras, encoding="utf-8")) if a.palabras else None

    if a.guion:
        cfg = json.load(open(a.guion, encoding="utf-8"))
        cfg.setdefault("musica", "auto")
        if a.musica:
            cfg["musica"] = a.musica
        if cfg["musica"] in (False, "no", None, ""):
            cfg["musica"] = None
        escenas, t = [], 0.0
        for i, d in enumerate(cfg["escenas"]):
            e = Escena(d, i, t)
            escenas.append(e)
            t += e.dur
        render(escenas, [], cfg, a.salida, a.hasta, palabras, cfg.get("subtitulos", True) and not a.sin_subtitulos)
    else:
        if not a.video:
            sys.exit("Falta el VIDEO o --guion")
        e = Escena({"archivo": os.path.abspath(a.video)}, 0, 0.0)
        cfg = {"categoria": a.categoria, "titular": a.titular, "fecha": a.fecha,
               "musica": None if a.musica in (None, "no") else a.musica}
        render([e], cortes_de_escena(e.archivo, e.dur), cfg, a.salida, a.hasta, palabras, not a.sin_subtitulos)


if __name__ == "__main__":
    main()
