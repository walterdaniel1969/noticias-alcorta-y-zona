#!/usr/bin/env python3
"""Actualiza los resultados de las quinielas (números a la cabeza) del portal.

Fuente: monitor de loterías de LA NACION, https://www.lanacion.com.ar/loterias/
(muestra los últimos sorteos de cada quiniela con su número a la cabeza).

Quinielas: Santa Fe, de la Ciudad (ex Nacional), de la Provincia (Buenos Aires) y Córdoba.
Sorteos: La Previa, La Primera, Matutina, Vespertina y Nocturna (lunes a sábado).

Escribe:
  - quinielas.json   (lo lee el bloque QUINIELAS de la portada)
  - quinielas.html   (página /quinielas, solo entre los comentarios QUINIELAS PÁGINA)

Guarda los últimos 7 días con sorteos. Si la fuente falla o no se entiende, deja todo como
estaba. Nunca inventa números. Lo corre GitHub Actions (.github/workflows/quinielas.yml).
"""
import datetime as dt
import html
import json
import os
import re
import sys
import urllib.request

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATOS = os.path.join(RAIZ, "quinielas.json")
PAGINA = os.path.join(RAIZ, "quinielas.html")
FUENTE = "https://www.lanacion.com.ar/loterias/"
AR = dt.timezone(dt.timedelta(hours=-3))
DIAS = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
         "noviembre", "diciembre"]
SORTEOS = ["Previa", "Primera", "Matutina", "Vespertina", "Nocturna"]
HORAS = {"Previa": "10:15", "Primera": "12:00", "Matutina": "15:00", "Vespertina": "18:00", "Nocturna": "21:00"}
# nombre en el portal -> cómo aparece en la fuente (expresión regular)
QUINIELAS = [
    ("Santa Fe", r"Quiniela de Santa Fe"),
    ("Ciudad (ex Nacional)", r"Quiniela de la Ciudad(?: \(ex Quiniela Nacional\))?"),
    ("Provincia de Bs. As.", r"Quiniela de la Provincia"),
    ("Córdoba", r"Quiniela de C[oó]rdoba"),
]
DIAS_GUARDADOS = 7


def leer(url):
    req = urllib.request.Request(url, headers={
        "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131 Safari/537.36",
        "Accept-Language": "es-AR,es;q=0.9"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", "replace")


def a_texto(crudo):
    crudo = re.sub(r"(?is)<(script|style|noscript)\b.*?</\1>", " ", crudo)
    texto = html.unescape(re.sub(r"<[^>]+>", " ", crudo))
    return re.sub(r"\s+", " ", texto)


SORTEO_RE = r"(Previa|Primera|Matutina|Vespertina|Nocturna|Turista)"
PRIMERO = re.compile(SORTEO_RE + r"\s*-\s*[A-Za-zÁÉÍÓÚáéíóú]+\s*(\d{2})/(\d{2})/(\d{4})\s*(\d{4})")
SIGUIENTE = re.compile(r"(\d{2})/(\d{2})\s*-\s*" + SORTEO_RE + r"\s*(\d{4})")


def interpretar(texto):
    """{"Santa Fe": [(fecha, sorteo, numero), ...], ...} con lo que muestra la fuente."""
    res = {}
    for nombre, patron in QUINIELAS:
        for m in re.finditer(patron, texto):
            tramo = texto[m.end():m.end() + 700]
            corte = tramo.find("Ver resultados")
            if corte >= 0:
                tramo = tramo[:corte]
            p = PRIMERO.match(tramo.lstrip())
            if not p:
                continue  # es una mención en el menú, no el recuadro de resultados
            anio = int(p.group(4))
            primera = dt.date(anio, int(p.group(3)), int(p.group(2)))
            sorteos = [(primera, p.group(1), p.group(5))]
            for s in SIGUIENTE.finditer(tramo):
                d = dt.date(anio, int(s.group(2)), int(s.group(1)))
                if d > primera:  # cruce de año (diciembre / enero)
                    d = dt.date(anio - 1, d.month, d.day)
                sorteos.append((d, s.group(3), s.group(4)))
            res[nombre] = [x for x in sorteos if x[1] in SORTEOS]
            break
    return res


def fecha_larga(d):
    return f"{DIAS[d.weekday()]} {d.day} de {MESES[d.month - 1]} de {d.year}"


def tabla_html(dia, valores):
    filas = []
    for nombre, _ in QUINIELAS:
        celdas = "".join(
            f'<td>{html.escape(valores.get(nombre, {}).get(s, "")) or "—"}</td>' for s in SORTEOS)
        filas.append(f"<tr><th scope=\"row\">{html.escape(nombre)}</th>{celdas}</tr>")
    cab = "".join(f"<th scope=\"col\">{s}<small>{HORAS[s]}</small></th>" for s in SORTEOS)
    return (f'<h2>{fecha_larga(dt.date.fromisoformat(dia))}</h2>\n'
            f'<div class="quinielas-tabla-envoltura"><table class="quinielas-tabla">'
            f'<thead><tr><th scope="col">Quiniela</th>{cab}</tr></thead><tbody>{"".join(filas)}</tbody></table></div>')


def actualizar_pagina(datos):
    if not os.path.exists(PAGINA):
        return
    with open(PAGINA, encoding="utf-8") as f:
        txt = f.read()
    ini_m, fin_m = "<!-- QUINIELAS PÁGINA - inicio -->", "<!-- QUINIELAS PÁGINA - fin -->"
    ini, fin = txt.index(ini_m) + len(ini_m), txt.index(fin_m)
    dias = sorted(datos["dias"], reverse=True)
    partes = [tabla_html(d, datos["dias"][d]) for d in dias]
    act = dt.datetime.fromisoformat(datos["actualizado"])
    partes.append(f'<p class="quinielas-pie">Números a la cabeza. Actualizado: {fecha_larga(act.date()).lower()}, '
                  f'{act:%H:%M} h. Fuente: monitor de loterías de LA NACION. Controlá siempre tu jugada con el '
                  f'extracto oficial en tu agencia o en la lotería que corresponda.</p>')
    txt = txt[:ini] + "\n" + "\n".join(partes) + "\n" + txt[fin:]
    hoy = dt.datetime.now(AR).date()
    txt = re.sub(r'(<span class="lugar">[^<]*</span>\s*<span>)[^<]*(</span>)',
                 lambda m: m.group(1) + fecha_larga(hoy) + m.group(2), txt, count=1)
    # Título con la fecha del último día con sorteos, para las búsquedas "quiniela de hoy".
    f = fecha_larga(dt.date.fromisoformat(dias[0])).lower()
    tit = f"Quiniela de hoy, {f}: Santa Fe, Nacional, Provincia y Córdoba — Noticias Alcorta y Zona"
    txt = re.sub(r"<title>[^<]*</title>", lambda m: f"<title>{tit}</title>", txt, count=1)
    txt = re.sub(r'(<meta (?:property="og:title"|name="twitter:title") content=")[^"]*(")',
                 lambda m: m.group(1) + tit + m.group(2), txt)
    txt = re.sub(r"<h1>Quiniela de hoy[^<]*</h1>", lambda m: f"<h1>Quiniela de hoy, {f}</h1>", txt, count=1)
    with open(PAGINA, "w", encoding="utf-8") as f:
        f.write(txt)


def main():
    datos = {"dias": {}}
    if os.path.exists(DATOS):
        with open(DATOS, encoding="utf-8") as f:
            datos = json.load(f)
    try:
        nuevos = interpretar(a_texto(leer(FUENTE)))
    except Exception as e:
        print("Aviso: no pude leer la fuente:", e, file=sys.stderr)
        return
    if not nuevos:
        print("Aviso: la fuente no tiene el formato esperado; no cambio nada.", file=sys.stderr)
        return
    hoy = dt.datetime.now(AR).date()
    cambios = []
    for nombre, sorteos in nuevos.items():
        for d, sorteo, numero in sorteos:
            if d > hoy or (hoy - d).days > 10:
                continue
            dia = datos["dias"].setdefault(d.isoformat(), {}).setdefault(nombre, {})
            if dia.get(sorteo) != numero:
                dia[sorteo] = numero
                cambios.append(f"{nombre} {sorteo} {d:%d/%m}: {numero}")
    print("Leído:", {k: len(v) for k, v in nuevos.items()})
    if not cambios:
        print("Sin cambios.")
        return
    for d in sorted(datos["dias"])[:-DIAS_GUARDADOS]:
        del datos["dias"][d]
    datos["actualizado"] = dt.datetime.now(AR).replace(microsecond=0).isoformat()
    datos["fuente"] = "Monitor de loterías de LA NACION"
    datos["orden"] = [n for n, _ in QUINIELAS]
    datos["sorteos"] = SORTEOS
    datos["horas"] = HORAS
    with open(DATOS, "w", encoding="utf-8") as f:
        json.dump(datos, f, ensure_ascii=False, indent=1, sort_keys=True)
    actualizar_pagina(datos)
    print("Quinielas actualizadas:", "; ".join(cambios))


if __name__ == "__main__":
    main()
