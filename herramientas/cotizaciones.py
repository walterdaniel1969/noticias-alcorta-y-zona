#!/usr/bin/env python3
"""Actualiza solo el bloque COTIZACIONES DEL DÍA de index.html.

Fuentes:
  - Dólar oficial, blue y MEP (venta y compra): https://dolarapi.com/v1/dolares
    (oficial = "oficial", blue = "blue", MEP = "bolsa").
  - Pizarra Rosario (soja, maíz, trigo, $/tonelada): Cámara Arbitral de Cereales de la
    Bolsa de Comercio de Rosario, https://www.cac.bcr.com.ar/es/precios-de-pizarra
    Si un grano figura "S/C" (sin cotización) se muestra el valor estimativo que publica la
    Cámara, con la aclaración "estimativo (S/C)" en lugar de "por tonelada".

Si una fuente falla, se dejan sus valores y su fecha anteriores. Nunca inventa datos.
Lo corre GitHub Actions (.github/workflows/cotizaciones.yml) cada hora en días hábiles.
"""
import datetime as dt
import html
import json
import os
import re
import sys
import urllib.request

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDEX = os.path.join(RAIZ, "index.html")
ESTADO = os.path.join(RAIZ, "herramientas", "cotizaciones.json")
AR = dt.timezone(dt.timedelta(hours=-3))
DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
         "noviembre", "diciembre"]


def leer(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (NoticiasAlcortaYZona cotizaciones)"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", "replace")


def pesos(v):
    """1625 -> $1.625 ; 1661.9 -> $1.661,90"""
    v = float(v)
    if abs(v - round(v)) < 0.005:
        return "$" + f"{int(round(v)):,}".replace(",", ".")
    s = f"{v:,.2f}"
    return "$" + s.replace(",", "X").replace(".", ",").replace("X", ".")


def fecha_larga(d):
    return f"{DIAS[d.weekday()]} {d.day} de {MESES[d.month - 1]} de {d.year}"


def dolar():
    datos = json.loads(leer("https://dolarapi.com/v1/dolares"))
    por_casa = {x["casa"]: x for x in datos}
    res = {}
    for nombre, casa in (("Oficial", "oficial"), ("Blue", "blue"), ("MEP", "bolsa")):
        x = por_casa[casa]
        res[nombre] = (pesos(x["venta"]), "Compra " + pesos(x["compra"]))
    fechas = [dt.datetime.fromisoformat(por_casa[c]["fechaActualizacion"].replace("Z", "+00:00")).astimezone(AR)
              for c in ("oficial", "blue", "bolsa")]
    return res, max(fechas).date()


def pizarra():
    crudo = leer("https://www.cac.bcr.com.ar/es/precios-de-pizarra")
    texto = html.unescape(re.sub(r"<[^>]+>", " ", crudo))
    texto = re.sub(r"\s+", " ", texto)
    m = re.search(r"Precios Pizarra del d[ií]a (\d{2})/(\d{2})/(\d{4})", texto)
    if not m:
        raise ValueError("no encontré la fecha de la pizarra")
    fecha = dt.date(int(m.group(3)), int(m.group(2)), int(m.group(1)))
    res = {}
    for nombre, patron in (("Soja", r"Soja"), ("Maíz", r"Ma[ií]z"), ("Trigo", r"Trigo")):
        mm = re.search(patron + r"\s+(S/C[^$]*)?\$\s*([\d.]+),(\d{2})", texto)
        if mm:
            valor = float(mm.group(2).replace(".", "") + "." + mm.group(3))
            # S/C (E): sin operaciones ese día; la Cámara publica un valor estimativo.
            res[nombre] = (pesos(valor), "estimativo (S/C)" if mm.group(1) else "por tonelada")
    if not res:
        raise ValueError("no encontré precios de pizarra")
    return res, fecha


def poner_item(bloque, nombre, valor, detalle):
    patron = (r'(<span class="cotizaciones-nombre">' + re.escape(nombre) + r'</span><span class="cotizaciones-valor">)'
              r'[^<]*(</span><span class="cotizaciones-detalle">)[^<]*(</span>)')
    nuevo, n = re.subn(patron, lambda m: m.group(1) + valor + m.group(2) + detalle + m.group(3), bloque, count=1)
    if n == 0:
        raise ValueError("no encontré el ítem " + nombre)
    return nuevo


def main():
    with open(INDEX, encoding="utf-8") as f:
        txt = f.read()
    ini = txt.index("<!-- COTIZACIONES DEL DÍA - inicio -->")
    fin = txt.index("<!-- COTIZACIONES DEL DÍA - fin -->")
    bloque = txt[ini:fin]
    estado = {}
    if os.path.exists(ESTADO):
        with open(ESTADO, encoding="utf-8") as f:
            estado = json.load(f)
    cambios = []
    try:
        valores, fecha = dolar()
        for nombre, (v, d) in valores.items():
            bloque = poner_item(bloque, nombre, v, d)
        estado["dolar"] = fecha.isoformat()
        cambios.append("dólar")
    except Exception as e:
        print("Aviso: dólar sin actualizar:", e, file=sys.stderr)
    try:
        valores, fecha = pizarra()
        for nombre, (v, d) in valores.items():
            bloque = poner_item(bloque, nombre, v, d)
        estado["pizarra"] = fecha.isoformat()
        cambios.append("pizarra")
    except Exception as e:
        print("Aviso: pizarra sin actualizar:", e, file=sys.stderr)
    if not cambios:
        print("Sin datos nuevos.")
        return
    ahora = dt.datetime.now(AR)
    partes = [f"Actualizado: {fecha_larga(ahora)}, {ahora:%H:%M} h"]
    if estado.get("dolar"):
        partes.append("Dólar: " + fecha_larga(dt.date.fromisoformat(estado["dolar"])) + " (DolarApi)")
    if estado.get("pizarra"):
        partes.append("Pizarra: " + fecha_larga(dt.date.fromisoformat(estado["pizarra"]))
                      + " (Cámara Arbitral de Cereales, Bolsa de Comercio de Rosario)")
    pie_nuevo = " · ".join(partes)
    # Solo se reescribe el pie si cambió algún valor o fecha (no por la hora sola).
    previo = re.search(r'<div class="cotizaciones-pie">([^<]*)</div>', bloque).group(1)
    sin_hora = lambda s: re.sub(r"^Actualizado: [^·]*· ", "", s)
    if bloque == txt[ini:fin] and sin_hora(previo) == sin_hora(pie_nuevo):
        print("Sin cambios.")
        return
    bloque = re.sub(r'(<div class="cotizaciones-pie">)[^<]*(</div>)', lambda m: m.group(1) + pie_nuevo + m.group(2), bloque, count=1)
    with open(INDEX, "w", encoding="utf-8") as f:
        f.write(txt[:ini] + bloque + txt[fin:])
    with open(ESTADO, "w", encoding="utf-8") as f:
        json.dump(estado, f, ensure_ascii=False, indent=2)
    print("Cotizaciones actualizadas:", ", ".join(cambios), "|", pie_nuevo)


if __name__ == "__main__":
    main()
