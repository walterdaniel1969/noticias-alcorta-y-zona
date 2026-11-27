#!/usr/bin/env python3
"""Genera las placas (foto) o Reels (video) para redes de las notas en cola.

Lo corre GitHub Actions (.github/workflows/placas.yml) cada vez que cambia
herramientas/redes/cola.json. Para cada nota de la cola:
  - si tiene "video" (ruta del repo, ej. video/x.mp4) -> redes/<id>.mp4 (Reel 1080x1920)
  - si no -> descarga "foto" (URL o ruta del repo) -> redes/<id>.jpg (placa 1080x1350)
Las notas procesadas pasan a herramientas/redes/hechas.json.

Formato de cada nota en cola.json:
  {"id": "...", "categoria": "Alcorta", "fecha": "Jueves 26 de noviembre de 2026",
   "titular": "...", "bajada": "...", "foto": "https://... o img/x.jpg", "video": "video/x.mp4" (opcional)}
"""
import io
import json
import os
import subprocess
import sys
import tempfile
import urllib.request

from PIL import Image, ImageDraw, ImageFilter, ImageFont

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
COLA = os.path.join(AQUI, "cola.json")
HECHAS = os.path.join(AQUI, "hechas.json")
SALIDA = os.path.join(RAIZ, "redes")
LOGO = os.path.join(AQUI, "logo.png")
F = os.path.join(AQUI, "fuentes")
FUENTE_TIT = os.path.join(F, "DejaVuSerif-Bold.ttf")
FUENTE_SANS_B = os.path.join(F, "DejaVuSans-Bold.ttf")
FUENTE_SANS = os.path.join(F, "DejaVuSans.ttf")

ROJO = (200, 16, 46)
AMARILLO = (255, 214, 0)
OSCURO = (14, 14, 18)
MARGEN = 64


# ---------------------------------------------------------------- utilidades
def cubrir(im, w, h):
    r = max(w / im.width, h / im.height)
    im = im.resize((round(im.width * r), round(im.height * r)), Image.LANCZOS)
    x, y = (im.width - w) // 2, (im.height - h) // 2
    return im.crop((x, y, x + w, y + h))


def envolver(draw, texto, fuente, ancho):
    lineas, actual = [], ""
    for p in texto.split():
        prueba = (actual + " " + p).strip()
        if draw.textlength(prueba, font=fuente) <= ancho:
            actual = prueba
        else:
            if actual:
                lineas.append(actual)
            actual = p
    if actual:
        lineas.append(actual)
    return lineas


def logo(ancho):
    im = Image.open(LOGO).convert("RGBA")
    return im.resize((ancho, round(im.height * ancho / im.width)), Image.LANCZOS)


def pegar_con_sombra(lienzo, im, pos):
    sombra = Image.new("RGBA", (im.width + 40, im.height + 40), (0, 0, 0, 0))
    sombra.paste(Image.new("RGBA", im.size, (0, 0, 0, 150)), (20, 26), im)
    sombra = sombra.filter(ImageFilter.GaussianBlur(10))
    lienzo.paste(sombra, (pos[0] - 20, pos[1] - 20), sombra)
    lienzo.paste(im, pos, im)


def abrir_foto(ref):
    if ref.startswith("http"):
        req = urllib.request.Request(ref, headers={"User-Agent": "Mozilla/5.0 (NoticiasAlcorta placas)"})
        with urllib.request.urlopen(req, timeout=60) as r:
            datos = r.read()
        return Image.open(io.BytesIO(datos)).convert("RGB")
    return Image.open(os.path.join(RAIZ, ref.lstrip("/"))).convert("RGB")


def titular_ajustado(d, titular, ancho, tamanos, max_lineas):
    for tam in tamanos:
        ft = ImageFont.truetype(FUENTE_TIT, tam)
        lineas = envolver(d, titular, ft, ancho)
        if len(lineas) <= max_lineas:
            return ft, lineas, tam
    return ft, lineas[:max_lineas], tam


# ------------------------------------------------------------------- placa
def placa(n, salida):
    W, H = 1080, 1350
    lienzo = Image.new("RGB", (W, H), OSCURO)
    alto_foto = 760
    lienzo.paste(cubrir(abrir_foto(n["foto"]), W, alto_foto), (0, 0))
    grad = Image.new("L", (1, alto_foto))
    for y in range(alto_foto):
        grad.putpixel((0, y), int(255 * max(0, (y - alto_foto * 0.45) / (alto_foto * 0.55)) ** 1.6))
    lienzo.paste(Image.new("RGB", (W, alto_foto), OSCURO), (0, 0), grad.resize((W, alto_foto)))
    lienzo = lienzo.convert("RGBA")
    d = ImageDraw.Draw(lienzo)
    d.rectangle((0, 0, W, 14), fill=ROJO)
    pegar_con_sombra(lienzo, logo(190), (MARGEN - 16, 36))

    ft, lineas, tam = titular_ajustado(d, n["titular"], W - 2 * MARGEN, (64, 58, 54, 50, 46), 5)
    al = int(tam * 1.18)
    fb = ImageFont.truetype(FUENTE_SANS, 33)
    todas_b = envolver(d, n["bajada"], fb, W - 2 * MARGEN)
    lineas_b = todas_b[:3]
    if len(todas_b) > 3:
        lineas_b[-1] = lineas_b[-1].rstrip(".,;:") + "…"
    pie_y = H - 120
    y = pie_y - 40 - (60 + 26 + len(lineas) * al + 24 + len(lineas_b) * 44)

    fc = ImageFont.truetype(FUENTE_SANS_B, 30)
    cat = n["categoria"].upper()
    wc = d.textlength(cat, font=fc)
    d.rounded_rectangle((MARGEN, y, MARGEN + wc + 44, y + 56), radius=10, fill=ROJO)
    d.text((MARGEN + 22, y + 11), cat, font=fc, fill="white")
    d.text((MARGEN + wc + 68, y + 14), n["fecha"], font=ImageFont.truetype(FUENTE_SANS, 28), fill=(220, 220, 220))
    y += 86
    for ln in lineas:
        d.text((MARGEN, y), ln, font=ft, fill="white")
        y += al
    y += 24
    for ln in lineas_b:
        d.text((MARGEN, y), ln, font=fb, fill=(205, 205, 210))
        y += 44

    d.rectangle((0, pie_y, W, H), fill=AMARILLO)
    d.text((MARGEN, pie_y + 22), "noticiasalcortayzona.com", font=ImageFont.truetype(FUENTE_SANS_B, 38), fill=OSCURO)
    d.text((MARGEN, pie_y + 72), "Nota completa en el link de la bio", font=ImageFont.truetype(FUENTE_SANS, 28), fill=(60, 50, 0))
    fa = ImageFont.truetype(FUENTE_SANS_B, 30)
    marca = "@noticias.alcorta"
    d.text((W - MARGEN - d.textlength(marca, font=fa), pie_y + 44), marca, font=fa, fill=ROJO)
    lienzo.convert("RGB").save(salida, quality=90)


# -------------------------------------------------------------------- reel
def reel(n, salida):
    W, H, TOP, VID_H = 1080, 1920, 270, 1130
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    m = 60
    d.rectangle((0, 0, W, TOP), fill=OSCURO + (235,))
    d.rectangle((0, 0, W, 14), fill=ROJO)
    pegar_con_sombra(ov, logo(200), (m - 10, 36))
    fc = ImageFont.truetype(FUENTE_SANS_B, 36)
    cat = n["categoria"].upper()
    wc = d.textlength(cat, font=fc)
    d.rounded_rectangle((W - m - wc - 52, 104, W - m, 170), radius=12, fill=ROJO)
    d.text((W - m - wc - 26, 116), cat, font=fc, fill="white")
    y0 = TOP + VID_H
    d.rectangle((0, y0, W, H), fill=OSCURO + (240,))
    ft, lineas, tam = titular_ajustado(d, n["titular"], W - 2 * m, (58, 52, 48, 44), 4)
    al = int(tam * 1.18)
    y = y0 + 40
    for ln in lineas:
        d.text((m, y), ln, font=ft, fill="white")
        y += al
    y += 26
    d.rounded_rectangle((m, y, m + 640, y + 70), radius=14, fill=AMARILLO)
    d.text((m + 24, y + 15), "noticiasalcortayzona.com", font=ImageFont.truetype(FUENTE_SANS_B, 34), fill=OSCURO)
    with tempfile.TemporaryDirectory() as tmp:
        marco = os.path.join(tmp, "marco.png")
        ov.save(marco)
        video = os.path.join(RAIZ, n["video"].lstrip("/"))
        filtro = (
            "[0:v]split[a][b];"
            "[a]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=30:2,eq=brightness=-0.18,setsar=1[bg];"
            "[b]scale=-2:1130,setsar=1[fg];"
            "[bg][fg]overlay=(W-w)/2:270[v];[v][1:v]overlay=0:0[o]"
        )
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-i", video, "-i", marco, "-filter_complex", filtro,
             "-map", "[o]", "-map", "0:a?", "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
             "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", salida],
            check=True,
        )


# -------------------------------------------------------------------- main
def leer(ruta):
    if not os.path.exists(ruta):
        return []
    with open(ruta, encoding="utf-8") as f:
        return json.load(f)


def main():
    cola, hechas = leer(COLA), leer(HECHAS)
    os.makedirs(SALIDA, exist_ok=True)
    pendientes, errores = [], 0
    for n in cola:
        try:
            if n.get("video"):
                destino = os.path.join(SALIDA, n["id"] + ".mp4")
                reel(n, destino)
            else:
                destino = os.path.join(SALIDA, n["id"] + ".jpg")
                placa(n, destino)
            n["archivo"] = "redes/" + os.path.basename(destino)
            hechas.append(n)
            print("OK", n["id"], "->", n["archivo"])
        except Exception as e:  # dejamos la nota en la cola para reintentar
            errores += 1
            n["intentos"] = n.get("intentos", 0) + 1
            print("ERROR", n.get("id"), e, file=sys.stderr)
            if n["intentos"] < 3:
                pendientes.append(n)
            else:
                n["error"] = str(e)[:300]
                hechas.append(n)
    with open(COLA, "w", encoding="utf-8") as f:
        json.dump(pendientes, f, ensure_ascii=False, indent=2)
    with open(HECHAS, "w", encoding="utf-8") as f:
        json.dump(hechas[-200:], f, ensure_ascii=False, indent=2)
    print(f"Listo. {len(cola) - len(pendientes)} procesadas, {errores} con error.")


if __name__ == "__main__":
    main()
