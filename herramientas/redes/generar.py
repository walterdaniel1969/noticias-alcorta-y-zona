#!/usr/bin/env python3
"""Genera las placas (foto) o Reels (video) para redes de las notas en cola.

Lo corre GitHub Actions (.github/workflows/placas.yml) cada vez que cambia
herramientas/redes/cola.json. Para cada nota de la cola:
  - si tiene "video" (ruta del repo, ej. video/x.mp4) -> redes/<id>.mp4 (Reel 1080x1920)
  - si no -> descarga "foto" (URL o ruta del repo) -> redes/<id>.jpg (placa 1080x1350) y ADEMÁS
    un Reel con el formato de los Misterios (pedido del dueño, 27/12/2026). Ese Reel NO va a main (pesaría
    mucho): se sube a la rama "reels", que guarda solo los últimos, y el link queda en hechas.json ("reel").
    Opcionales para ese Reel: "titular_corto" (hasta ~70 letras), "carteles" (hasta 3, ver
    reel_de_nota) y "fotos" (más fotos del hecho). "primicia": true -> solo la placa, para no demorar
    (pedido del dueño, 27/12/2026). "formato": "placa" -> solo la placa (necrológicas).
Las notas procesadas pasan a herramientas/redes/hechas.json.

Placa semanal de recomendados (enlaces de afiliado de /recomendados.json):
  {"id": "recomendados-AAAA-MM-DD", "tipo": "recomendados", "fecha": "...",
   "titular": "Recomendados de la semana", "productos": ["id1", "id2", "id3", "id4"]}
  -> redes/<id>.jpg con 2 a 4 productos (foto, nombre y precio tomados de recomendados.json).

Formato de cada nota en cola.json:
  {"id": "...", "categoria": "Alcorta", "fecha": "Jueves 26 de noviembre de 2026",
   "titular": "...", "bajada": "...", "foto": "https://... o img/x.jpg", "video": "video/x.mp4" (opcional)}
"""
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import time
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
    if os.path.isabs(ref) and os.path.exists(ref):
        return Image.open(ref).convert("RGB")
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


# ------------------------------------------------------ placa de recomendados
def placa_recomendados(n, salida):
    with open(os.path.join(RAIZ, "recomendados.json"), encoding="utf-8") as f:
        todos = {p["id"]: p for p in json.load(f).get("productos", [])}
    prods = [todos[i] for i in n.get("productos", []) if i in todos][:4]
    if len(prods) < 2:
        raise ValueError("hacen falta al menos 2 productos de recomendados.json")
    W, H = 1080, 1350
    lienzo = Image.new("RGBA", (W, H), OSCURO)
    d = ImageDraw.Draw(lienzo)
    d.rectangle((0, 0, W, 14), fill=ROJO)
    pegar_con_sombra(lienzo, logo(150), (MARGEN - 16, 36))
    fc = ImageFont.truetype(FUENTE_SANS_B, 28)
    cat = "RECOMENDADOS"
    wc = d.textlength(cat, font=fc)
    x0 = MARGEN + 170
    d.rounded_rectangle((x0, 60, x0 + wc + 40, 112), radius=10, fill=ROJO)
    d.text((x0 + 20, 70), cat, font=fc, fill="white")
    d.text((x0, 126), n.get("fecha", ""), font=ImageFont.truetype(FUENTE_SANS, 26), fill=(220, 220, 220))
    ft = ImageFont.truetype(FUENTE_TIT, 56)
    d.text((MARGEN, 210), n.get("titular") or "Recomendados de la semana", font=ft, fill="white")

    pie_y = H - 120
    top, gap = 300, 24
    cols = 2
    filas = (len(prods) + 1) // 2
    cw = (W - 2 * MARGEN - gap) // cols
    ch = (pie_y - 30 - top - gap * (filas - 1)) // filas
    fn = ImageFont.truetype(FUENTE_SANS_B, 26)
    fp = ImageFont.truetype(FUENTE_SANS_B, 38)
    fx = ImageFont.truetype(FUENTE_SANS_B, 22)
    for k, p in enumerate(prods):
        cx = MARGEN + (k % cols) * (cw + gap)
        cy = top + (k // cols) * (ch + gap)
        if len(prods) == 3 and k == 2:  # el tercero centrado abajo
            cx = (W - cw) // 2
        d.rounded_rectangle((cx, cy, cx + cw, cy + ch), radius=18, fill="white")
        alto_img = ch - 150
        try:
            im = abrir_foto(p["imagen"])
            im.thumbnail((cw - 40, alto_img - 20), Image.LANCZOS)
            lienzo.paste(im, (cx + (cw - im.width) // 2, cy + 10 + (alto_img - 20 - im.height) // 2))
        except Exception as e:  # sin foto: queda la tarjeta con el texto
            print("sin foto", p.get("id"), e, file=sys.stderr)
        y = cy + alto_img
        lt = envolver(d, p["titulo"], fn, cw - 36)
        if len(lt) > 2:
            lt = [lt[0], lt[1].rsplit(" ", 1)[0].rstrip(".,;:") + "…"]
        for ln in lt:
            d.text((cx + 18, y), ln, font=fn, fill=OSCURO)
            y += 32
        if p.get("precio"):
            d.text((cx + 18, cy + ch - 56), p["precio"], font=fp, fill=OSCURO)
        extra = (p.get("extra") or "").split("·")[0].strip()
        if extra and "OFF" in extra:
            we = d.textlength(extra, font=fx)
            d.rounded_rectangle((cx + cw - we - 44, cy + ch - 52, cx + cw - 14, cy + ch - 16), radius=8, fill=(28, 122, 69))
            d.text((cx + cw - we - 29, cy + ch - 48), extra, font=fx, fill="white")

    d.rectangle((0, pie_y, W, H), fill=AMARILLO)
    d.text((MARGEN, pie_y + 22), "noticiasalcortayzona.com/recomendados", font=ImageFont.truetype(FUENTE_SANS_B, 34), fill=OSCURO)
    d.text((MARGEN, pie_y + 70), "Links en la bio · Enlaces de afiliado", font=ImageFont.truetype(FUENTE_SANS, 26), fill=(60, 50, 0))
    lienzo.convert("RGB").save(salida, quality=90)


# -------------------------------------------------------------------- reel
def reel(n, salida):
    """Reel con la plantilla Premium (reel_premium.py); si falla, usa la plantilla anterior (reel_pro.py).

    - "guion": "ruta/guion.json" -> edición completa desde tomas crudas (escenas, carteles, transiciones).
    - "video": "video/x.mp4"     -> un solo video con la plantilla Premium encima.
    - "sin_subtitulos": true     -> no transcribe (para videos que ya traen texto).
    """
    premium = os.path.join(AQUI, "reel_premium.py")
    if n.get("guion"):
        args = [sys.executable, premium, "--guion", os.path.join(RAIZ, n["guion"].lstrip("/")), salida]
        if n.get("sin_subtitulos"):
            args.append("--sin-subtitulos")
        subprocess.run(args, check=True)
        return
    video = os.path.join(RAIZ, n["video"].lstrip("/"))
    args = [sys.executable, premium, video, salida, "--categoria", n["categoria"], "--titular", n["titular"],
            "--fecha", n.get("fecha", "")]
    if n.get("musica"):
        args += ["--musica", str(n["musica"])]
    if n.get("sin_subtitulos"):
        args.append("--sin-subtitulos")
    try:
        subprocess.run(args, check=True)
    except subprocess.CalledProcessError as e:
        print("Aviso: la plantilla Premium falló, uso la anterior:", e, file=sys.stderr)
        viejo = [sys.executable, os.path.join(AQUI, "reel_pro.py"), video, n["categoria"], n["titular"], salida]
        if n.get("sin_subtitulos"):
            viejo.append("--sin-subtitulos")
        subprocess.run(viejo, check=True)


# ------------------------------------------------- Reel de una nota con foto
def frases(texto, tope=105, maximo=3):
    """Parte la bajada en frases cortas para los carteles, sin cortar palabras ni datos."""
    limpio = re.sub(r"[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F]", "", texto or "").strip()
    salida = []
    for f in re.split(r"(?<=[.!?])\s+(?=[A-ZÁÉÍÓÚÑ¿¡0-9])", limpio):
        f = f.strip()
        if len(f) > tope:  # frase larga: dos carteles, cortando en la coma o el punto y coma más centrado
            cortes = [m.end() for m in re.finditer(r"[;,:]\s", f) if 25 < m.end() < len(f) - 25]
            if cortes:
                c = min(cortes, key=lambda k: abs(k - len(f) / 2))
                salida += [f[:c].rstrip(" ,;:") + "…", "…" + f[c:].strip()]
                continue
        if f:
            salida.append(f)
    return salida[:maximo]


def guion_de_nota(n, fotos):
    """Mismo formato que los Reels de Misterios: apertura con titular y pin del lugar, un cartel por escena,
    tarjeta «Leé la nota», cierre con la web, y música original.

    "carteles" (opcional, hasta 3) son como los "texto" de reel_premium.py, por ejemplo:
      {"estilo": "dato", "valor": "5:28", "etiqueta": "el llamado a los bomberos"}
      {"estilo": "capitulo", "titulo": "Quedó atrapado", "subtitulo": "Usaron herramientas de rescate"}
      {"estilo": "texto", "texto": "El auto chocó contra una alcantarilla"}
      {"estilo": "cita", "texto": "...", "autor": "..."}   (solo frases textuales de la fuente)
    Si no están, salen solos de la bajada.
    """
    carteles = (n.get("carteles") or [{"estilo": "texto", "texto": f} for f in frases(n.get("bajada"))])[:3]
    escenas = [{"duracion": 4.5}] + [{"duracion": 4.5, "texto": c} for c in carteles] + [{"duracion": 4.5}]
    for i, e in enumerate(escenas):
        e["archivo"] = fotos[i % len(fotos)]
    return {"categoria": n["categoria"], "titular": n.get("titular_corto") or n["titular"], "fecha": n.get("fecha", ""),
            "subtitulos": False, "musica": "auto", "escenas": escenas}


def reel_de_nota(n, salida):
    with tempfile.TemporaryDirectory() as tmp:
        rutas = []
        for i, ref in enumerate([n["foto"], *n.get("fotos", [])][:5]):
            try:
                ruta = os.path.join(tmp, f"foto{i}.jpg")
                abrir_foto(ref).save(ruta, quality=95)
                rutas.append(ruta)
            except Exception:
                if not i:
                    raise
        guion = os.path.join(tmp, "guion.json")
        with open(guion, "w", encoding="utf-8") as f:
            json.dump(guion_de_nota(n, rutas), f, ensure_ascii=False)
        subprocess.run([sys.executable, os.path.join(AQUI, "reel_premium.py"), "--guion", guion, salida,
                        "--sin-subtitulos"], check=True)


def subir_reel(video, ident, guardar=8):
    """Sube el Reel a la rama "reels" (un solo commit, sin historia, con los últimos) y devuelve su link."""
    env = dict(os.environ, GIT_INDEX_FILE=os.path.join(tempfile.mkdtemp(), "indice"))
    for k in ("GIT_AUTHOR_NAME", "GIT_COMMITTER_NAME"):
        env[k] = "placas-bot"
    for k in ("GIT_AUTHOR_EMAIL", "GIT_COMMITTER_EMAIL"):
        env[k] = "placas-bot@users.noreply.github.com"

    def git(*a, ok=True, entrada=None):
        p = subprocess.run(["git", "-C", RAIZ, *a], env=env, text=True, capture_output=True, input=entrada)
        if ok and p.returncode:
            raise RuntimeError("git " + a[0] + ": " + p.stderr[-300:])
        return p

    nombre = f"{int(time.time())}-{ident}{os.path.splitext(video)[1]}"  # también sirve para una placa .jpg
    blob = git("hash-object", "-w", video).stdout.strip()
    for intento in range(4):
        previo = git("ls-remote", "origin", "refs/heads/reels").stdout.split()
        previo = previo[0] if previo else ""
        filas = []
        if previo:
            git("fetch", "-q", "--depth", "1", "origin", previo)
            filas = git("ls-tree", previo).stdout.splitlines()
        filas = sorted((f for f in filas if f.endswith((".mp4", ".jpg"))), key=lambda f: f.split("\t")[1])[-(guardar - 1):]
        filas.append(f"100644 blob {blob}\t{nombre}")
        arbol = git("mktree", "--missing", entrada="\n".join(filas) + "\n").stdout.strip()
        sha = git("commit-tree", arbol, "-m", "[CF-Pages-Skip] [skip ci] Reels para redes").stdout.strip()
        p = git("push", "-q", f"--force-with-lease=refs/heads/reels:{previo}", "origin", f"{sha}:refs/heads/reels", ok=False)
        if p.returncode == 0:
            return f"https://raw.githubusercontent.com/walterdaniel1969/noticias-alcorta-y-zona/{sha}/{nombre}"
        time.sleep(2 + intento * 2)
    raise RuntimeError("no se pudo subir el Reel: " + p.stderr[-300:])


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
            if n.get("video") or n.get("guion"):
                destino = os.path.join(SALIDA, n["id"] + ".mp4")
                reel(n, destino)
            elif n.get("tipo") == "recomendados":
                destino = os.path.join(SALIDA, n["id"] + ".jpg")
                placa_recomendados(n, destino)
            else:
                destino = os.path.join(SALIDA, n["id"] + ".jpg")
                placa(n, destino)
                if n.get("formato") != "placa" and not n.get("primicia"):
                    try:  # sin Reel no se frena: sale con la placa
                        with tempfile.TemporaryDirectory() as tmp:
                            video = os.path.join(tmp, "reel.mp4")
                            reel_de_nota(n, video)
                            n["reel"] = subir_reel(video, n["id"])
                        print("REEL", n["reel"])
                    except Exception as e:
                        print("Aviso: quedó solo la placa de", n["id"], e, file=sys.stderr)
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
