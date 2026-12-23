#!/usr/bin/env python3
"""Vigía de fuentes: revisa cada 5 minutos los medios de la zona (sin usar Claude) y anota lo nuevo.

Lo corre GitHub Actions («Vigía de fuentes», .github/workflows/vigia.yml en main) sobre la rama `vigia`.
- fuentes.json: lista de fuentes (RSS o página) a revisar.
- vistos.json: links ya vistos (para no repetir).
- pendientes.json: lo nuevo de las últimas 6 h que menciona Alcorta o la zona (o es misterio). La guardia lo lee primero.
Commits con [CF-Pages-Skip]: no dispara publicaciones de Cloudflare.
"""
import datetime as dt, html, json, os, re, sys, unicodedata, urllib.request
from email.utils import parsedate_to_datetime

AQUI = os.path.dirname(os.path.abspath(__file__))
AR = dt.timezone(dt.timedelta(hours=-3))
AHORA = dt.datetime.now(AR)
UA = {"User-Agent": "Mozilla/5.0 (compatible; VigiaNoticiasAlcorta/1.0; +https://noticiasalcortayzona.com)"}

def norm(s):
    s = unicodedata.normalize("NFKD", s.lower()).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", s)

ZONA = [norm(x) for x in json.load(open(os.path.join(AQUI, "zona.json"), encoding="utf-8"))]
MISTERIO = ["ovni", "fantasma", "aparicion", "paranormal", "misterio", "misteriosa", "misterioso", "luces extranas",
            "luz extrana", "leyenda", "embrujad", "objeto volador", "extrano fenomeno"]
URGENTE = ["choque", "accidente", "muri", "fallec", "incendio", "detenid", "aprehendid", "allanamiento", "alerta",
           "corte", "evacu", "temporal", "granizo", "robo", "asalto", "baleado", "herido", "volco", "vuelco", "desaparec"]

def bajar(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.read().decode(r.headers.get_content_charset() or "utf-8", "replace")

def items_rss(txt):
    out = []
    for it in re.findall(r"<item\b.*?</item>|<entry\b.*?</entry>", txt, re.S):
        t = re.search(r"<title[^>]*>(.*?)</title>", it, re.S)
        l = re.search(r"<link>(.*?)</link>", it, re.S) or re.search(r'<link[^>]*href="([^"]+)"', it)
        d = re.search(r"<pubDate>(.*?)</pubDate>|<published>(.*?)</published>|<updated>(.*?)</updated>", it, re.S)
        if not (t and l): continue
        titulo = html.unescape(re.sub(r"<!\[CDATA\[|\]\]>|<[^>]+>", "", t.group(1))).strip()
        link = html.unescape(re.sub(r"<!\[CDATA\[|\]\]>", "", l.group(1))).strip()
        fecha = None
        if d:
            v = next(x for x in d.groups() if x).strip()
            try: fecha = parsedate_to_datetime(v)
            except Exception:
                try: fecha = dt.datetime.fromisoformat(v.replace("Z", "+00:00"))
                except Exception: fecha = None
        out.append((titulo, link, fecha))
    return out

def items_html(txt, base, patron):
    out, vistos = [], set()
    for href, cuerpo in re.findall(r'<a\b[^>]*href="([^"#]+)"[^>]*>(.*?)</a>', txt, re.S):
        titulo = html.unescape(re.sub(r"<[^>]+>", " ", cuerpo))
        titulo = re.sub(r"\s+", " ", titulo).strip()
        if len(titulo) < 35: continue
        link = urllib.request.urljoin(base, href)
        if patron and not re.search(patron, link): continue
        if link in vistos: continue
        vistos.add(link); out.append((titulo, link, None))
    return out[:60]

def cargar(nombre, defecto):
    p = os.path.join(AQUI, nombre)
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else defecto

def main():
    fuentes = cargar("fuentes.json", [])
    vistos = cargar("vistos.json", {})
    pend = cargar("pendientes.json", [])
    primera_vez = not vistos
    nuevos, errores = [], []
    for f in fuentes:
        try:
            txt = bajar(f["url"])
            items = items_rss(txt) if f.get("tipo") == "rss" else items_html(txt, f["url"], f.get("patron"))
        except Exception as e:
            errores.append(f'{f["nombre"]}: {e.__class__.__name__}'); continue
        for titulo, link, fecha in items:
            if link in vistos: continue
            vistos[link] = AHORA.isoformat(timespec="minutes")
            if primera_vez: continue
            if fecha and (AHORA - fecha.astimezone(AR)) > dt.timedelta(hours=6): continue
            t = norm(titulo + " " + link.replace("-", " "))
            zona = [z for z in ZONA if re.search(r"\b" + re.escape(z) + r"\b", t)]
            mist = any(m in t for m in MISTERIO)
            if not (zona or mist or f.get("todo")): continue
            nuevos.append({"visto": AHORA.isoformat(timespec="minutes"), "fuente": f["nombre"], "titulo": titulo,
                           "link": link, "zona": zona[:3], "misterio": mist,
                           "urgente": any(u in t for u in URGENTE), "alcorta": "alcorta" in zona})
    corte = AHORA - dt.timedelta(hours=6)
    pend = [p for p in pend if dt.datetime.fromisoformat(p["visto"]) >= corte] + nuevos
    # vistos: solo los últimos 4 días
    lim = (AHORA - dt.timedelta(days=4)).isoformat()
    vistos = {k: v for k, v in vistos.items() if v >= lim}
    json.dump(vistos, open(os.path.join(AQUI, "vistos.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    json.dump(pend, open(os.path.join(AQUI, "pendientes.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump({"ultima_revision": AHORA.isoformat(timespec="minutes"), "fuentes": len(fuentes),
               "errores": errores}, open(os.path.join(AQUI, "estado.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"nuevos: {len(nuevos)} | pendientes 6 h: {len(pend)} | errores: {errores}")
    for n in nuevos: print(" +", n["fuente"], "|", n["titulo"])

if __name__ == "__main__":
    main()
