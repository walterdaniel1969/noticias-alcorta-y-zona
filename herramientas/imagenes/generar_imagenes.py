#!/usr/bin/env python3
"""Genera imágenes realistas gratis (sin plan ni límite diario) para las series del portal.

Lo corre GitHub Actions (.github/workflows/imagenes.yml) cuando cambia
herramientas/imagenes/pedidos.json. Formato:
  [{"id": "ruta15-2B", "prompt": "...", "ancho": 1080, "alto": 1920}]
Cada imagen queda en herramientas/imagenes/salida/<id>.jpg. Las que ya existen no se repiten.
"""
import json, os, sys, time, urllib.parse, urllib.request

from PIL import Image

AQUI = os.path.dirname(os.path.abspath(__file__))
SALIDA = os.path.join(AQUI, "salida")
PEDIDOS = os.path.join(AQUI, "pedidos.json")


def bajar(url, destino):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 noticiasalcortayzona"})
    with urllib.request.urlopen(req, timeout=240) as r:
        datos = r.read()
        tipo = r.headers.get("Content-Type", "")
    if not tipo.startswith("image/") or len(datos) < 20000:
        raise RuntimeError(f"respuesta no es imagen ({tipo}, {len(datos)} bytes)")
    with open(destino, "wb") as f:
        f.write(datos)
    limpiar(destino)


def limpiar(destino):
    """Saca la marca de la esquina de abajo: recorta el borde inferior y vuelve al tamaño original."""
    im = Image.open(destino).convert("RGB")
    w, h = im.size
    corte = int(h * 0.05)
    nh = h - corte
    nw = int(w * nh / h)
    x = (w - nw) // 2
    escala = max(1.0, 1080 / w)  # el servicio gratis a veces entrega más chico: llevar a 1080 de ancho
    im.crop((x, 0, x + nw, nh)).resize((round(w * escala), round(h * escala)), Image.LANCZOS).save(destino, quality=92)


def main():
    os.makedirs(SALIDA, exist_ok=True)
    pedidos = json.load(open(PEDIDOS, encoding="utf-8"))
    errores = 0
    for p in pedidos:
        destino = os.path.join(SALIDA, p["id"] + ".jpg")
        if os.path.exists(destino):
            continue
        prompt = p["prompt"] + " Photorealistic, documentary photo, natural light, film grain, no text, no watermark."
        ancho, alto = p.get("ancho", 1080), p.get("alto", 1920)
        url = ("https://image.pollinations.ai/prompt/" + urllib.parse.quote(prompt)
               + f"?width={ancho}&height={alto}&model=flux&nologo=true&enhance=false&seed={abs(hash(p['id'])) % 100000}")
        for intento in range(4):
            try:
                bajar(url, destino)
                print("OK", p["id"])
                break
            except Exception as e:
                print("reintento", p["id"], intento + 1, e, file=sys.stderr)
                time.sleep(20 * (intento + 1))
        else:
            errores += 1
            print("ERROR", p["id"], file=sys.stderr)
    print(f"Listo, {errores} con error.")


if __name__ == "__main__":
    main()
