#!/usr/bin/env python3
"""Genera el feed RSS (feed.xml) y el mapa de noticias para Google News (sitemap-noticias.xml).

- feed.xml: las 30 notas más nuevas (sirve para Google News, lectores de noticias y agregadores).
- sitemap-noticias.xml: las notas de los últimos 2 días, con el formato de "News sitemap" de Google.

Toma el orden de sitemap.xml (las más nuevas arriba) y los datos de cada página notas/<id>.html.
Lo llaman publicar.py (al publicar una tanda) y fotos_locales.py (cuando las fotos pasan al portal).
Uso manual: python3 herramientas/feeds.py
"""
import datetime as dt
import email.utils
import html
import os
import re
from zoneinfo import ZoneInfo

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITIO = "https://noticiasalcortayzona.com"
NOMBRE = "Noticias Alcorta y Zona"
AR = ZoneInfo("America/Argentina/Buenos_Aires")
MAX_FEED = 30
DIAS_NEWS = 2


def meta(pagina, prop):
    m = re.search(r'<meta (?:property|name)="' + re.escape(prop) + r'" content="([^"]*)"', pagina)
    return html.unescape(m.group(1)) if m else ""


def fecha_nota(valor):
    """'2026-11-30T06:45:00-03:00' o '2026-11-30' -> datetime con zona (sin hora: 12:00)."""
    try:
        d = dt.datetime.fromisoformat(valor)
    except ValueError:
        return None
    if d.tzinfo is None:
        if len(valor) <= 10:
            d = d.replace(hour=12)
        d = d.replace(tzinfo=AR)
    return d


def notas_en_orden():
    with open(os.path.join(RAIZ, "sitemap.xml"), encoding="utf-8") as f:
        s = f.read()
    res = []
    for nid in re.findall(r"<loc>" + re.escape(SITIO) + r"/notas/([^<]+)</loc>", s):
        ruta = os.path.join(RAIZ, "notas", nid + ".html")
        if not os.path.exists(ruta):
            continue
        with open(ruta, encoding="utf-8") as f:
            p = f.read()
        cat = re.search(r'<span class="chip">([^<]*)</span>', p)
        res.append({
            "id": nid,
            "url": f"{SITIO}/notas/{nid}",
            "titulo": meta(p, "og:title"),
            "bajada": meta(p, "og:description"),
            "foto": meta(p, "og:image"),
            "categoria": html.unescape(cat.group(1)) if cat else "",
            "fecha": fecha_nota(meta(p, "article:published_time")),
            "publicado": meta(p, "article:published_time"),
        })
    return res


def x(s):
    return html.escape(s, quote=True)


def escribir_feed(notas):
    items = []
    for n in notas[:MAX_FEED]:
        tipo = "image/jpeg" if n["foto"].lower().endswith((".jpg", ".jpeg")) else "image/png" if n["foto"].lower().endswith(".png") else "image/webp"
        items.append(
            "    <item>\n"
            f"      <title>{x(n['titulo'])}</title>\n"
            f"      <link>{n['url']}?utm_source=rss&amp;utm_medium=feed</link>\n"
            f"      <guid isPermaLink=\"true\">{n['url']}</guid>\n"
            f"      <description>{x(n['bajada'])}</description>\n"
            + (f"      <category>{x(n['categoria'])}</category>\n" if n["categoria"] else "")
            + (f"      <pubDate>{email.utils.format_datetime(n['fecha'])}</pubDate>\n" if n["fecha"] else "")
            + (f"      <enclosure url=\"{x(n['foto'])}\" type=\"{tipo}\" length=\"0\" />\n"
               f"      <media:content url=\"{x(n['foto'])}\" medium=\"image\" />\n" if n["foto"] else "")
            + "    </item>\n"
        )
    ahora = email.utils.format_datetime(dt.datetime.now(AR))
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom" xmlns:media="http://search.yahoo.com/mrss/">\n'
        "  <channel>\n"
        f"    <title>{NOMBRE}</title>\n"
        f"    <link>{SITIO}/</link>\n"
        "    <description>Noticias de Alcorta, la región y el país. Al instante y de cerca.</description>\n"
        "    <language>es-AR</language>\n"
        f"    <lastBuildDate>{ahora}</lastBuildDate>\n"
        f"    <atom:link href=\"{SITIO}/feed.xml\" rel=\"self\" type=\"application/rss+xml\" />\n"
        f"    <image><url>{SITIO}/img/app/icono-192.png</url><title>{NOMBRE}</title><link>{SITIO}/</link></image>\n"
        + "".join(items)
        + "  </channel>\n</rss>\n"
    )
    with open(os.path.join(RAIZ, "feed.xml"), "w", encoding="utf-8") as f:
        f.write(xml)


def escribir_news(notas):
    limite = dt.datetime.now(AR) - dt.timedelta(days=DIAS_NEWS)
    urls = []
    for n in notas:
        if not n["fecha"] or n["fecha"] < limite:
            continue
        urls.append(
            "  <url>\n"
            f"    <loc>{n['url']}</loc>\n"
            "    <news:news>\n"
            f"      <news:publication><news:name>{NOMBRE}</news:name><news:language>es</news:language></news:publication>\n"
            f"      <news:publication_date>{n['fecha'].isoformat()}</news:publication_date>\n"
            f"      <news:title>{x(n['titulo'])}</news:title>\n"
            "    </news:news>\n"
            "  </url>\n"
        )
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
        'xmlns:news="http://www.google.com/schemas/sitemap-news/0.9">\n'
        + "".join(urls[:1000])
        + "</urlset>\n"
    )
    with open(os.path.join(RAIZ, "sitemap-noticias.xml"), "w", encoding="utf-8") as f:
        f.write(xml)
    return len(urls)


def main():
    notas = notas_en_orden()
    escribir_feed(notas)
    n = escribir_news(notas)
    print(f"Feeds: feed.xml con {min(len(notas), MAX_FEED)} notas, sitemap-noticias.xml con {n}.")


if __name__ == "__main__":
    main()
