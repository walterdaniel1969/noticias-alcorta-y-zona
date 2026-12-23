#!/usr/bin/env python3
"""Genera imágenes con Nano Banana Pro (fal.ai) usando la clave del dueño (secreto FAL_KEY de GitHub).

Lo corre .github/workflows/imagenes.yml cuando cambia herramientas/imagenes/pedidos.json.
Formato: [{"id": "ruta15-2B", "prompt": "...", "formato": "9:16", "calidad": "2K"}]
Salida: herramientas/imagenes/salida/<id>.jpg (las que ya existen no se repiten: cada una cuesta ~US$0,15).
"""
import json, os, sys, time, urllib.error, urllib.request

AQUI = os.path.dirname(os.path.abspath(__file__))
SALIDA = os.path.join(AQUI, "salida")
CLAVE = os.environ.get("FAL_KEY", "").strip().strip('"').strip("'")
if CLAVE.upper().startswith("FAL_KEY="):
    CLAVE = CLAVE.split("=", 1)[1].strip().strip('"').strip("'")


def pedir(url, datos=None):
    req = urllib.request.Request(url, data=json.dumps(datos).encode() if datos is not None else None,
                                 headers={"Authorization": "Key " + CLAVE, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.load(r)


def generar(p, destino):
    entrada = {"prompt": p["prompt"], "num_images": 1, "aspect_ratio": p.get("formato", "9:16"),
               "resolution": p.get("calidad", "2K"), "output_format": "jpeg"}
    puesto = pedir("https://queue.fal.run/fal-ai/nano-banana-pro", entrada)
    limite = time.time() + 300
    while time.time() < limite:
        time.sleep(3)
        est = pedir(puesto["status_url"])
        if est.get("status") == "COMPLETED":
            break
        if est.get("status") in ("FAILED", "ERROR"):
            raise RuntimeError("fal dijo que falló")
    else:
        raise RuntimeError("tardó más de 5 minutos")
    res = pedir(puesto["response_url"])
    url = res["images"][0]["url"]
    urllib.request.urlretrieve(url, destino)


def main():
    print("clave:", len(CLAVE), "caracteres, formato", "ok" if ":" in CLAVE else "raro")
    if not CLAVE:
        sys.exit("Falta el secreto FAL_KEY en GitHub.")
    os.makedirs(SALIDA, exist_ok=True)
    errores = 0
    for p in json.load(open(os.path.join(AQUI, "pedidos.json"), encoding="utf-8")):
        destino = os.path.join(SALIDA, p["id"] + ".jpg")
        if os.path.exists(destino):
            continue
        try:
            generar(p, destino)
            print("OK", p["id"])
        except urllib.error.HTTPError as e:
            errores += 1
            print("ERROR", p["id"], e.code, e.read().decode("utf-8", "replace")[:300], file=sys.stderr)
            if e.code in (401, 403):
                break  # clave o saldo: no tiene sentido seguir
        except Exception as e:  # sin reintentos automáticos: cada intento cobra
            errores += 1
            print("ERROR", p["id"], str(e)[:200], file=sys.stderr)
    print(f"Listo, {errores} con error.")


if __name__ == "__main__":
    main()
