#!/usr/bin/env python3
"""Reel "pro" 1080x1920 para Noticias Alcorta y Zona.

Uso: python3 reel_pro.py VIDEO CATEGORIA "TITULAR" SALIDA.mp4 [--sin-subtitulos]

- Marco con banda superior (logo + categoría) y banda inferior (titular + web).
- Animaciones: logo y categoría entran desde arriba/derecha, titular sube con fundido,
  barra de progreso roja debajo del video.
- Subtítulos automáticos (faster-whisper, español) palabra por palabra, con la palabra
  que se está diciendo resaltada en amarillo.
- Audio normalizado (loudnorm) y exportación de alta calidad.
Requiere: ffmpeg con libass, Pillow, faster-whisper (opcional) y las fuentes en
herramientas/redes/fuentes/ (Montserrat-ExtraBold.ttf, PlayfairDisplay-Bold.ttf).
"""
import json
import os
import subprocess
import sys
import tempfile

from PIL import Image, ImageDraw, ImageFilter, ImageFont

AQUI = os.path.dirname(os.path.abspath(__file__))
F = os.path.join(AQUI, "fuentes")
LOGO = os.path.join(AQUI, "logo.png")
ROJO, AMARILLO, OSCURO = (200, 16, 46), (255, 214, 0), (14, 14, 18)
W, H, TOP, VID_H = 1080, 1920, 270, 1130
M = 60


def fuente(nombre, tam, alternativa):
    ruta = os.path.join(F, nombre)
    return ImageFont.truetype(ruta if os.path.exists(ruta) else os.path.join(F, alternativa), tam)


def envolver(d, texto, f, ancho):
    out, cur = [], ""
    for p in texto.split():
        t = (cur + " " + p).strip()
        if d.textlength(t, font=f) <= ancho:
            cur = t
        else:
            out.append(cur)
            cur = p
    if cur:
        out.append(cur)
    return out


def duracion(video):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", video],
                       capture_output=True, text=True, check=True)
    return float(json.loads(r.stdout)["format"]["duration"])


def capas(tmp, categoria, titular):
    # 1) fondo fijo: bandas superior e inferior
    base = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(base)
    d.rectangle((0, 0, W, TOP), fill=OSCURO + (240,))
    d.rectangle((0, 0, W, 12), fill=ROJO)
    d.rectangle((0, TOP + VID_H, W, H), fill=OSCURO + (245,))
    base.save(os.path.join(tmp, "base.png"))

    # 2) logo con sombra
    lg = Image.open(LOGO).convert("RGBA")
    lg = lg.resize((200, round(lg.height * 200 / lg.width)), Image.LANCZOS)
    s = Image.new("RGBA", (lg.width + 40, lg.height + 40), (0, 0, 0, 0))
    s.paste(Image.new("RGBA", lg.size, (0, 0, 0, 150)), (20, 26), lg)
    s = s.filter(ImageFilter.GaussianBlur(10))
    s.paste(lg, (20, 20), lg)
    s.save(os.path.join(tmp, "logo.png"))

    # 3) chip de categoría
    fc = fuente("Montserrat-ExtraBold.ttf", 38, "DejaVuSans-Bold.ttf")
    tmpd = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    wc = int(tmpd.textlength(categoria.upper(), font=fc))
    chip = Image.new("RGBA", (wc + 56, 70), (0, 0, 0, 0))
    cd = ImageDraw.Draw(chip)
    cd.rounded_rectangle((0, 0, wc + 55, 69), radius=14, fill=ROJO)
    cd.text((28, 12), categoria.upper(), font=fc, fill="white")
    chip.save(os.path.join(tmp, "chip.png"))

    # 4) titular + web
    for tam in (60, 54, 50, 46):
        ft = fuente("PlayfairDisplay-Bold.ttf", tam, "DejaVuSerif-Bold.ttf")
        lineas = envolver(tmpd, titular, ft, W - 2 * M)
        if len(lineas) <= 4:
            break
    al = int(tam * 1.2)
    alto = len(lineas) * al + 26 + 72
    tit = Image.new("RGBA", (W, alto + 10), (0, 0, 0, 0))
    td = ImageDraw.Draw(tit)
    y = 0
    for ln in lineas:
        td.text((M, y), ln, font=ft, fill="white")
        y += al
    y += 26
    fw = fuente("Montserrat-ExtraBold.ttf", 32, "DejaVuSans-Bold.ttf")
    td.rounded_rectangle((M, y, M + 600, y + 66), radius=14, fill=AMARILLO)
    td.text((M + 26, y + 14), "noticiasalcortayzona.com", font=fw, fill=OSCURO)
    tit.save(os.path.join(tmp, "titular.png"))
    return wc + 56


def ts(t):
    h, r = divmod(max(t, 0), 3600)
    m, s = divmod(r, 60)
    return f"{int(h)}:{int(m):02d}:{s:05.2f}"


def subtitulos(video, ruta_ass):
    """Transcribe con faster-whisper y escribe un .ass. Devuelve cantidad de palabras."""
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        return 0
    import numpy as np
    try:
        crudo = subprocess.run(["ffmpeg", "-v", "error", "-i", video, "-vn", "-ac", "1", "-ar", "16000",
                                "-f", "f32le", "-"], capture_output=True, check=True).stdout
        audio = np.frombuffer(crudo, dtype=np.float32)
        if audio.size == 0:
            return 0
        modelo = WhisperModel("small", device="cpu", compute_type="int8")
        segs, _ = modelo.transcribe(audio, language="es", word_timestamps=True, vad_filter=True)
        palabras = [w for s in segs for w in (s.words or []) if w.word.strip()]
    except Exception as e:  # sin subtítulos antes que sin video
        print("Aviso: no se pudieron generar subtítulos:", e)
        return 0
    if not palabras:
        return 0
    # agrupar de a 3 palabras (cortar también en pausas)
    grupos, g = [], []
    for w in palabras:
        if g and (len(g) == 3 or w.start - g[-1].end > 0.6):
            grupos.append(g)
            g = []
        g.append(w)
    if g:
        grupos.append(g)
    y_sub = TOP + VID_H - 170
    cab = (
        "[Script Info]\nScriptType: v4.00+\nPlayResX: 1080\nPlayResY: 1920\nWrapStyle: 2\n\n"
        "[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, "
        "BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, "
        "Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
        "Style: Sub,Montserrat,74,&H00FFFFFF,&H00FFFFFF,&H00000000,&H96000000,1,0,0,0,"
        "100,100,0,0,1,6,3,2,60,60,0,1\n\n"
        "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
    )
    ev = []
    for g in grupos:
        for i, w in enumerate(g):
            fin = g[i + 1].start if i + 1 < len(g) else w.end + 0.15
            partes = []
            for j, x in enumerate(g):
                txt = x.word.strip().upper()
                partes.append("{\\c&H00D6FF&\\fscx108\\fscy108}" + txt + "{\\c&HFFFFFF&\\fscx100\\fscy100}" if j == i else txt)
            ev.append(f"Dialogue: 0,{ts(w.start)},{ts(fin)},Sub,,0,0,0,,{{\\pos(540,{y_sub})}}" + " ".join(partes))
    with open(ruta_ass, "w", encoding="utf-8") as f:
        f.write(cab + "\n".join(ev) + "\n")
    return len(palabras)


def main():
    if len(sys.argv) < 5:
        sys.exit(__doc__)
    video, categoria, titular, salida = sys.argv[1:5]
    con_subs = "--sin-subtitulos" not in sys.argv
    dur = duracion(video)
    with tempfile.TemporaryDirectory() as tmp:
        ancho_chip = capas(tmp, categoria, titular)
        ass = os.path.join(tmp, "subs.ass")
        n = subtitulos(video, ass) if con_subs else 0
        print(f"Subtítulos: {n} palabras")
        x_chip = W - M - ancho_chip
        y_tit = TOP + VID_H + 44
        filtro = (
            f"[0:v]split[a][b];"
            f"[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=30:2,"
            f"eq=brightness=-0.2:saturation=0.9,setsar=1[bg];"
            f"[b]scale=-2:{VID_H}:flags=lanczos,unsharp=5:5:0.6,setsar=1[fg];"
            f"[bg][fg]overlay=(W-w)/2:{TOP}[v0];"
            f"[v0][1:v]overlay=0:0[v1];"
            # logo: baja desde arriba con rebote suave (0 a 0.7 s)
            f"[v1][2:v]overlay=x={M - 30}:y='if(lt(t,0.7),-300+(316)*sin(t/0.7*PI/2)*1.08,16)'[v2];"
            # chip: entra desde la derecha (0.3 a 0.9 s)
            f"[v2][3:v]overlay=x='if(lt(t,0.3),{W},if(lt(t,0.9),{W}-({W}-{x_chip})*sin((t-0.3)/0.6*PI/2),{x_chip}))':y=100[v3];"
            # titular: sube y aparece (0.5 a 1.2 s)
            f"[4:v]format=rgba,fade=t=in:st=0.5:d=0.7:alpha=1[tit];"
            f"[v3][tit]overlay=x=0:y='if(lt(t,0.5),{y_tit}+80,if(lt(t,1.2),{y_tit}+80*(1-sin((t-0.5)/0.7*PI/2)),{y_tit}))'[v4];"
            # barra de progreso
            f"[v4]drawbox=x=0:y={TOP + VID_H - 8}:w=iw:h=8:color=black@0.5:t=fill,"
            f"drawbox=x=0:y={TOP + VID_H - 8}:w='iw*t/{dur:.3f}':h=8:color=0x{ROJO[0]:02X}{ROJO[1]:02X}{ROJO[2]:02X}:t=fill"
        )
        if n:
            filtro += f",subtitles={ass}:fontsdir={F}"
        filtro += ",fps=30,format=yuv420p[o]"
        cmd = ["ffmpeg", "-y", "-v", "error", "-i", video,
               "-loop", "1", "-i", os.path.join(tmp, "base.png"),
               "-loop", "1", "-i", os.path.join(tmp, "logo.png"),
               "-loop", "1", "-i", os.path.join(tmp, "chip.png"),
               "-loop", "1", "-i", os.path.join(tmp, "titular.png"),
               "-filter_complex", filtro, "-map", "[o]", "-map", "0:a?",
               "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
               "-t", f"{dur:.3f}", "-c:v", "libx264", "-preset", "slow", "-crf", "19",
               "-profile:v", "high", "-c:a", "aac", "-b:a", "160k", "-ar", "48000",
               "-movflags", "+faststart", salida]
        subprocess.run(cmd, check=True)
    print("OK", salida)


if __name__ == "__main__":
    main()
