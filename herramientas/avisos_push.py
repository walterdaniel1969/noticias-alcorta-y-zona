#!/usr/bin/env python3
"""(Respaldo) Manda el aviso de "Último momento" (OneSignal Web Push) de las notas nuevas de Alcorta.

Qué notas se avisan: las de categoría "Alcorta" y las marcadas ultimoMomento: true, que no
se hayan avisado antes (quedan anotadas en herramientas/redes/push_enviados.json).
Límites para no cansar a los lectores:
  - como máximo 3 avisos por día (hora argentina);
  - entre las 23:00 y las 8:00 no se manda: se programa para las 8:30.
Hoy los avisos los manda el editor automático con el conector de OneSignal (GUIA.md, 7 bis).
Este script queda de respaldo: solo actúa si algún día se carga el secreto ONESIGNAL_API_KEY (clave REST de la app en OneSignal → Settings → Keys & IDs).
Sin la clave, no manda nada y lo avisa en el registro de la corrida.
Lo corre GitHub Actions (.github/workflows/avisos.yml) cuando se publica una tanda.
Uso manual: ONESIGNAL_API_KEY=... python3 herramientas/avisos_push.py [--marcar-todo]
  --marcar-todo  marca todas las notas actuales como avisadas (sin mandar nada).
"""
import datetime as dt
import json
import os
import re
import sys
import urllib.request

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDEX = os.path.join(RAIZ, "index.html")
ESTADO = os.path.join(RAIZ, "herramientas", "redes", "push_enviados.json")
APP_ID = "22e7a8d1-2b3c-4780-9ee2-735407ceb41c"
SITIO = "https://noticiasalcortayzona.com"
AR = dt.timezone(dt.timedelta(hours=-3))
MAX_POR_DIA = 3


def notas_portada():
    with open(INDEX, encoding="utf-8") as f:
        txt = f.read()
    js = re.search(r"const NOTICIAS = (\[[\s\S]*?\n    \]);", txt).group(1)
    js = re.sub(r"^(\s*)([A-Za-z0-9_]+):", r'\1"\2":', js, flags=re.M)
    js = re.sub(r",(\s*[\]}])", r"\1", js)
    return json.loads(js)


def leer_estado():
    if os.path.exists(ESTADO):
        with open(ESTADO, encoding="utf-8") as f:
            return json.load(f)
    return {"avisadas": [], "envios": []}


def guardar_estado(e):
    e["avisadas"] = e["avisadas"][-500:]
    e["envios"] = e["envios"][-200:]
    with open(ESTADO, "w", encoding="utf-8") as f:
        json.dump(e, f, ensure_ascii=False, indent=2)


def recorte(t, n):
    t = re.sub(r"\s+", " ", t).strip()
    return t if len(t) <= n else t[: n - 1].rsplit(" ", 1)[0] + "…"


def enviar(clave, n, cuando):
    foto = n.get("foto", "")
    if foto and not foto.startswith("http"):
        foto = SITIO + "/" + foto.lstrip("/")
    titulo = "🔴 Último momento · Alcorta" if n.get("ultimoMomento") else "📰 Noticias Alcorta y Zona"
    texto = recorte(n["titular"], 150)
    cuerpo = {
        "app_id": APP_ID,
        "target_channel": "push",
        "included_segments": ["Total Subscriptions"],
        "headings": {"en": titulo, "es": titulo},
        "contents": {"en": texto, "es": texto},
        "url": f"{SITIO}/notas/{n['id']}?utm_source=push&utm_medium=onesignal",
        "chrome_web_icon": SITIO + "/img/app/icono-192.png",
        "chrome_web_badge": SITIO + "/img/marca/favicon-48.png",
        "web_push_topic": "ultimo-momento",
        "ttl": 6 * 3600,
        "name": "Nota " + n["id"][:100],
    }
    if foto:
        cuerpo["chrome_web_image"] = foto
    if cuando:
        cuerpo["send_after"] = cuando.isoformat()
    req = urllib.request.Request("https://api.onesignal.com/notifications?c=push",
                                 data=json.dumps(cuerpo).encode(), method="POST",
                                 headers={"Content-Type": "application/json", "Authorization": "Key " + clave})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode())


def main():
    estado = leer_estado()
    notas = notas_portada()
    if "--marcar-todo" in sys.argv:
        estado["avisadas"] = sorted(set(estado["avisadas"]) | {n["id"] for n in notas})
        guardar_estado(estado)
        print(f"Marcadas {len(notas)} notas como ya avisadas.")
        return
    candidatas = [n for n in notas if (n.get("categoria") == "Alcorta" or n.get("ultimoMomento"))
                  and n["id"] not in estado["avisadas"]]
    if not candidatas:
        print("No hay notas nuevas de Alcorta para avisar.")
        return
    clave = os.environ.get("ONESIGNAL_API_KEY", "").strip()
    if not clave:
        print("Aviso: falta el secreto ONESIGNAL_API_KEY; no se mandan avisos.", file=sys.stderr)
        return
    ahora = dt.datetime.now(AR)
    hoy = ahora.date().isoformat()
    usados = sum(1 for x in estado["envios"] if x.get("dia") == hoy)
    for n in reversed(candidatas):  # de la más vieja a la más nueva
        if usados >= MAX_POR_DIA:
            print("Límite diario alcanzado; quedan para otro día:", n["id"])
            continue
        cuando = None
        if ahora.hour >= 23 or ahora.hour < 8:
            dia = ahora.date() + dt.timedelta(days=1 if ahora.hour >= 23 else 0)
            cuando = dt.datetime(dia.year, dia.month, dia.day, 8, 30, tzinfo=AR)
        try:
            r = enviar(clave, n, cuando)
            estado["avisadas"].append(n["id"])
            estado["envios"].append({"id": n["id"], "dia": (cuando or ahora).date().isoformat(),
                                     "onesignal": r.get("id"), "programado": cuando.isoformat() if cuando else None})
            usados += 1
            print("Aviso enviado:", n["id"], "→", r.get("id"), "(programado " + cuando.strftime("%d/%m %H:%M") + ")" if cuando else "")
        except Exception as e:
            detalle = getattr(e, "read", lambda: b"")().decode("utf-8", "replace")[:300]
            print("ERROR al avisar", n["id"], e, detalle, file=sys.stderr)
    guardar_estado(estado)


if __name__ == "__main__":
    main()
