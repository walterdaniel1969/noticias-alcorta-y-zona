#!/usr/bin/env python3
"""Arma /mas-leidas.json: las 5 notas más vistas de las últimas 24-48 horas, según Google Analytics.

Lo corre GitHub Actions ("Lo más leído", .github/workflows/mas-leidas.yml) cada 2 horas.
portal.js lo muestra en la portada (arriba de "Últimas noticias") y en cada nota (arriba de
"Seguir leyendo"). Si hay menos de 3 notas, el bloque no aparece.

Necesita dos "secrets" del repositorio (Settings → Secrets and variables → Actions):
  GA4_PROPIEDAD    el número de la propiedad de Google Analytics (ej.: 471234567)
  GA4_CREDENCIALES el JSON completo de una "cuenta de servicio" de Google Cloud con la
                   API "Google Analytics Data API" activada, agregada como Lector en la propiedad.
Si faltan, avisa y termina sin error (el portal sigue igual).
Uso manual: GA4_PROPIEDAD=... GA4_CREDENCIALES="$(cat cuenta.json)" python3 herramientas/mas_leidas.py
"""
import html
import json
import os
import re
import sys
import urllib.request

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SALIDA = os.path.join(RAIZ, "mas-leidas.json")
SITIO = "https://noticiasalcortayzona.com"
CANTIDAD = 5


def token(credenciales):
    from google.oauth2 import service_account
    from google.auth.transport.requests import Request
    c = service_account.Credentials.from_service_account_info(
        credenciales, scopes=["https://www.googleapis.com/auth/analytics.readonly"])
    c.refresh(Request())
    return c.token


def informe(propiedad, tok, desde):
    cuerpo = {
        "dateRanges": [{"startDate": desde, "endDate": "today"}],
        "dimensions": [{"name": "pagePath"}],
        "metrics": [{"name": "screenPageViews"}],
        "dimensionFilter": {"filter": {"fieldName": "pagePath",
                                       "stringFilter": {"matchType": "BEGINS_WITH", "value": "/notas/"}}},
        "orderBys": [{"metric": {"metricName": "screenPageViews"}, "desc": True}],
        "limit": 60,
    }
    req = urllib.request.Request(
        f"https://analyticsdata.googleapis.com/v1beta/properties/{propiedad}:runReport",
        data=json.dumps(cuerpo).encode(), method="POST",
        headers={"Authorization": "Bearer " + tok, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def datos_nota(nid):
    ruta = os.path.join(RAIZ, "notas", nid + ".html")
    if not os.path.exists(ruta):
        return None
    with open(ruta, encoding="utf-8") as f:
        p = f.read()
    tit = re.search(r'<meta property="og:title" content="([^"]*)"', p)
    cat = re.search(r'<span class="chip">([^<]*)</span>', p)
    if not tit:
        return None
    titulo = html.unescape(tit.group(1)).replace(" — Noticias Alcorta y Zona", "").strip()
    return {"id": nid, "titulo": titulo, "categoria": html.unescape(cat.group(1)) if cat else ""}


def main():
    propiedad = os.environ.get("GA4_PROPIEDAD", "").strip()
    cred = os.environ.get("GA4_CREDENCIALES", "").strip()
    if not propiedad or not cred:
        print("Lo más leído: faltan GA4_PROPIEDAD o GA4_CREDENCIALES; no se actualiza.")
        return
    tok = token(json.loads(cred))
    vistas = {}
    for desde in ("yesterday", "2daysAgo"):  # si ayer y hoy hay pocas visitas, se amplía a 3 días
        vistas = {}
        for fila in informe(propiedad, tok, desde).get("rows", []):
            ruta = fila["dimensionValues"][0]["value"]
            nid = ruta.split("?")[0].split("#")[0][len("/notas/"):].rstrip("/")
            nid = nid[:-5] if nid.endswith(".html") else nid
            vistas[nid] = vistas.get(nid, 0) + int(fila["metricValues"][0]["value"])
        if len([v for v in vistas.values() if v > 0]) >= CANTIDAD:
            break
    notas = []
    for nid, _ in sorted(vistas.items(), key=lambda x: -x[1]):
        d = datos_nota(nid)
        if d:
            notas.append(d)
        if len(notas) == CANTIDAD:
            break
    anterior = None
    if os.path.exists(SALIDA):
        with open(SALIDA, encoding="utf-8") as f:
            anterior = json.load(f).get("notas")
    if notas == anterior:
        print("Lo más leído: sin cambios.")
        return
    with open(SALIDA, "w", encoding="utf-8") as f:
        json.dump({"notas": notas}, f, ensure_ascii=False, indent=1)
    print("Lo más leído:", ", ".join(n["id"] for n in notas))


if __name__ == "__main__":
    sys.exit(main())
