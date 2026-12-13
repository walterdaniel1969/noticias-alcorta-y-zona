#!/usr/bin/env python3
"""Publica las notas programadas cuando llega su hora.

Cada archivo herramientas/programadas/*.json con la forma
  {"publicar_desde": "2026-12-20T09:00:00-03:00", "notas": [ ...notas como para publicar.py... ]}
se publica con herramientas/publicar.py cuando la hora ya pasó, y se borra.
Los archivos que son una lista simple (sin "publicar_desde") se dejan como están.
"""
import datetime as dt, glob, json, os, subprocess, sys, tempfile

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ahora = dt.datetime.now(dt.timezone.utc)
publicadas = 0
for ruta in sorted(glob.glob(os.path.join(RAIZ, "herramientas", "programadas", "*.json"))):
    try:
        with open(ruta, encoding="utf-8") as f:
            datos = json.load(f)
    except Exception as e:
        print("No pude leer", ruta, e, file=sys.stderr); continue
    if not isinstance(datos, dict) or "publicar_desde" not in datos:
        continue
    if dt.datetime.fromisoformat(datos["publicar_desde"]) > ahora:
        print("Todavía no:", os.path.basename(ruta), datos["publicar_desde"]); continue
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as t:
        json.dump(datos["notas"], t, ensure_ascii=False)
    r = subprocess.run([sys.executable, "-I", os.path.join(RAIZ, "herramientas", "publicar.py"), t.name])
    os.unlink(t.name)
    if r.returncode == 0:
        os.remove(ruta); publicadas += len(datos["notas"])
        print("Publicada:", os.path.basename(ruta))
print("Notas publicadas:", publicadas)
