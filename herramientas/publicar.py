#!/usr/bin/env python3
"""Publica notas nuevas en el portal Noticias Alcorta y Zona.

Uso:
    python3 herramientas/publicar.py notas_nuevas.json

notas_nuevas.json es una lista de notas (la primera queda arriba de todo):
[
  {
    "id": "slug-unico-de-la-nota",
    "categoria": "Alcorta" | "Región" | "Provincia" | "Nacional" | "Internacional" | "Deportes" | ...,
    "fecha": "Jueves 26 de noviembre de 2026",
    "fecha_iso": "2026-11-26",
    "foto": "https://.../foto.jpg",          (URL absoluta o ruta img/...)
    "alt": "Descripción de la foto",
    "pieVideo": "Pie de foto. Foto: X. Fuente: Y, 26 de noviembre de 2026.",
    "titular": "...",
    "bajada": "...",
    "cuerpo": ["párrafo 1", "párrafo 2", ..., "Jueves 26 de noviembre de 2026.",
               "📰 Nota completa y audio en noticiasalcortayzona.com (link en bio)",
               "#Hashtag #NoticiasAlcorta"]
  }
]

Qué hace:
  1. Agrega las notas al principio de la lista NOTICIAS de index.html.
  2. Saca de la portada las notas más viejas (sin destacada/ultimoMomento) para
     mantener la misma cantidad que había. Sus páginas en notas/ quedan.
  3. Crea notas/<id>.html copiando el diseño de una nota existente.
  4. Agrega cada nota al sitemap.xml.
  5. Escribe la portada ya armada dentro del HTML (herramientas/portada_estatica.js).
  6. Actualiza el feed RSS y el mapa de noticias para Google News (herramientas/feeds.py) y las
     páginas de secciones, archivo, quiénes somos y 404 (herramientas/secciones.py).

La fecha de publicación lleva la hora argentina del momento (ej. 2026-11-30T06:45:00-03:00)
si fecha_iso es hoy; si no, queda solo el día.
"""
import html
import json
import os
import re
import sys
import urllib.parse

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDEX = os.path.join(RAIZ, "index.html")
NOTAS_DIR = os.path.join(RAIZ, "notas")
SITEMAP = os.path.join(RAIZ, "sitemap.xml")
PLANTILLA = os.path.join(NOTAS_DIR, "acrobatas-ice-libertad.html")
SITIO = "https://noticiasalcortayzona.com"


def js_str(s):
    return json.dumps(s, ensure_ascii=False)


def entrada_js(n):
    lineas = ["      {"]
    for k in ("id", "categoria", "fecha"):
        lineas.append(f"        {k}: {js_str(n[k])},")
    for k in ("destacada", "ultimoMomento"):
        if n.get(k):
            lineas.append(f"        {k}: true,")
    for k in ("foto", "alt", "pieVideo", "titular", "bajada"):
        lineas.append(f"        {k}: {js_str(n[k])},")
    lineas.append("        cuerpo: [")
    for p in n["cuerpo"]:
        lineas.append(f"          {js_str(p)},")
    lineas.append("        ]")
    lineas.append("      },")
    return "\n".join(lineas) + "\n"


def dividir_entradas(bloque):
    """Devuelve [(inicio, fin)] de cada objeto de nivel superior del array."""
    res, prof, i, ini, en_str, esc = [], 0, 0, None, False, False
    while i < len(bloque):
        c = bloque[i]
        if en_str:
            if esc:
                esc = False
            elif c == "\\":
                esc = True
            elif c == '"':
                en_str = False
        else:
            if c == '"':
                en_str = True
            elif c == "{":
                if prof == 0:
                    ini = i
                prof += 1
            elif c == "}":
                prof -= 1
                if prof == 0:
                    fin = i + 1
                    if fin < len(bloque) and bloque[fin] == ",":
                        fin += 1
                    res.append((ini, fin))
        i += 1
    return res


MAX_PORTADA = 24


def actualizar_index(nuevas):
    with open(INDEX, encoding="utf-8") as f:
        txt = f.read()
    m = re.search(r"const NOTICIAS = \[\n", txt)
    if not m:
        sys.exit("No encontré 'const NOTICIAS = [' en index.html")
    ini_arr = m.end()
    fin_arr = txt.index("\n    ];", ini_arr)
    bloque = txt[ini_arr:fin_arr]
    entradas = dividir_entradas(bloque)
    ids_existentes = re.findall(r'^\s*id: "([^"]+)"', bloque, re.M)
    for n in nuevas:
        if n["id"] in ids_existentes or os.path.exists(os.path.join(NOTAS_DIR, n["id"] + ".html")):
            sys.exit(f"Ya existe una nota con id {n['id']}")
    total = len(entradas)
    # La portada guarda hasta MAX_PORTADA notas: se sacan las más viejas (del final)
    # que no sean destacada/ultimoMomento. Sus páginas en notas/ quedan.
    a_sacar = max(0, total + len(nuevas) - MAX_PORTADA)
    quitar = []
    # Las MAX_PORTADA más nuevas no se tocan nunca, aunque no sean destacadas (31/12/2026: la nota del accidente
    # que cargó el dueño salía de la portada apenas entraba la siguiente, porque las viejas eran destacadas).
    recientes = max(0, MAX_PORTADA - len(nuevas))
    for ini, fin in reversed(entradas[recientes:]):
        if a_sacar == 0:
            break
        trozo = bloque[ini:fin]
        if "destacada: true" in trozo or "ultimoMomento: true" in trozo:
            continue
        quitar.append((ini, fin))
        a_sacar -= 1
    for ini, fin in sorted(quitar, reverse=True):
        # borrar también la línea en blanco / sangría alrededor
        while ini > 0 and bloque[ini - 1] in " \t":
            ini -= 1
        while fin < len(bloque) and bloque[fin] in " \t\n":
            fin += 1
        bloque = bloque[:ini] + bloque[fin:]
    bloque = bloque.rstrip() + "\n"
    nuevo_bloque = "".join(entrada_js(n) for n in nuevas) + bloque
    txt = txt[:ini_arr] + nuevo_bloque + txt[fin_arr:]
    with open(INDEX, "w", encoding="utf-8") as f:
        f.write(txt)
    return total


def url_abs(foto):
    if foto.startswith("http"):
        return foto
    return SITIO + "/" + foto.lstrip("/")


def src_nota(foto):
    return foto if foto.startswith("http") else "/" + foto.lstrip("/")


def tarjeta_seguir(r):
    e = html.escape
    return (
        f'<a class="seguir-card" href="/notas/{r["id"]}"><span class="seguir-foto">'
        f'<img src="{e(src_nota(r["foto"]))}" alt="{e(r["alt"])}" loading="lazy" /></span>'
        f'<span class="seguir-cuerpo"><span class="seguir-cat">{e(r["categoria"])}</span>'
        f'<span class="seguir-tit">{e(r["titular"])}</span></span></a>'
    )


def portada_actual():
    """Lee id/categoria/foto/alt/titular de las notas de la portada."""
    with open(INDEX, encoding="utf-8") as f:
        txt = f.read()
    ini = txt.index("const NOTICIAS = [")
    fin = txt.index("\n    ];", ini)
    bloque = txt[ini:fin]
    res = []
    for a, b in dividir_entradas(bloque[bloque.index("[") + 1:]):
        trozo = bloque[bloque.index("[") + 1:][a:b]
        d = {}
        for k in ("id", "categoria", "foto", "alt", "titular"):
            mm = re.search(rf'^\s*{k}: ("(?:[^"\\]|\\.)*")', trozo, re.M)
            d[k] = json.loads(mm.group(1)) if mm else ""
        res.append(d)
    return res


COLA_REDES = re.compile(
    r"(?:#.*|.*\(link en bio\).*|(?:Este\s+)?(?:lunes|martes|miércoles|jueves|viernes|sábado|domingo)\s+\d{1,2}\s+de\s+\w+\s+de\s+\d{4}\.?)",
    re.I | re.S,
)


def cuerpo_web(parrafos):
    """El cuerpo para la página web: sin la cola pensada para Instagram (fecha suelta,
    "Nota completa y audio en ... (link en bio)" y hashtags). Solo saca esos párrafos del final."""
    ps = list(parrafos)
    while len(ps) > 1 and COLA_REDES.fullmatch(ps[-1].strip()):
        ps.pop()
    return ps


def crear_pagina(n, relacionadas):
    e = html.escape
    with open(PLANTILLA, encoding="utf-8") as f:
        t = f.read()
    url = f"{SITIO}/notas/{n['id']}"
    img = url_abs(n["foto"])
    tit, baj = n["titular"], n["bajada"]

    def meta(patron, valor):
        nonlocal t
        t, k = re.subn(patron, lambda m: m.group(1) + e(valor) + m.group(2), t, count=1)
        if k == 0:
            sys.exit(f"Plantilla: no encontré {patron}")

    t = re.sub(r"<title>.*?</title>", lambda m: f"<title>{e(tit)} — Noticias Alcorta y Zona</title>", t, count=1)
    meta(r'(<meta name="description" content=")[^"]*(")', baj)
    meta(r'(<link rel="canonical" href=")[^"]*(")', url)
    meta(r'(<meta property="og:title" content=")[^"]*(")', tit)
    meta(r'(<meta property="og:description" content=")[^"]*(")', baj)
    meta(r'(<meta property="og:url" content=")[^"]*(")', url)
    meta(r'(<meta property="og:image" content=")[^"]*(")', img)
    meta(r'(<meta property="article:published_time" content=")[^"]*(")', n["_publicado"])
    meta(r'(<meta name="twitter:title" content=")[^"]*(")', tit)
    meta(r'(<meta name="twitter:description" content=")[^"]*(")', baj)
    meta(r'(<meta name="twitter:image" content=")[^"]*(")', img)
    ld = {
        "@context": "https://schema.org",
        "@type": "NewsArticle",
        "headline": tit,
        "description": baj,
        "image": [img],
        "datePublished": n["_publicado"],
        "dateModified": n["_publicado"],
        "author": {"@type": "Organization", "name": "Noticias Alcorta y Zona", "url": SITIO + "/"},
        "publisher": {
            "@type": "NewsMediaOrganization",
            "name": "Noticias Alcorta y Zona",
            "url": SITIO + "/",
            "logo": {"@type": "ImageObject", "url": SITIO + "/img/og-portada.jpg"},
        },
        "mainEntityOfPage": {"@type": "WebPage", "@id": url},
    }
    t = re.sub(
        r'(<script type="application/ld\+json">\n).*?(\n    </script>)',
        lambda m: m.group(1) + json.dumps(ld, ensure_ascii=False, indent=2) + m.group(2),
        t, count=1, flags=re.S,
    )
    # Barra de fecha
    t = re.sub(
        r'(<span class="lugar">[^<]*</span>\n\s*<span>)[^<]*(</span>)',
        lambda m: m.group(1) + e(n["fecha"]) + m.group(2), t, count=1,
    )
    parrafos = cuerpo_web(n["cuerpo"])
    palabras = len(" ".join([tit, baj] + parrafos).split())
    minutos = max(1, round(palabras / 200))
    articulo = (
        '<a class="volver" href="/">← Volver a la portada</a>\n'
        f'        <div class="meta"><span class="chip">{e(n["categoria"])}</span><span>{e(n["fecha"])}</span>'
        f'<span aria-hidden="true">·</span><span>{minutos} min de lectura</span></div>\n'
        f"        <h1>{e(tit)}</h1>\n"
        f'        <p class="bajada">{e(baj)}</p>\n'
    )
    if os.path.exists(os.path.join(RAIZ, "audio", "notas", n["id"] + ".mp3")):
        articulo += (
            '        <div class="audio-nota"><span class="etiqueta">🔊 Escuchar noticia</span>'
            f'<audio controls preload="metadata" src="/audio/notas/{n["id"]}.mp3"></audio></div>\n'
        )
    ws = urllib.parse.quote(f"{tit} — {url}?utm_source=whatsapp&utm_medium=compartir", safe="/:")
    articulo += (
        '        <div class="compartir" role="group" aria-label="Compartir esta nota">\n'
        f'          <a class="compartir-ws" href="https://wa.me/?text={ws}" target="_blank" rel="noopener">Compartir por WhatsApp</a>\n'
        f'          <button class="compartir-copiar" type="button" id="btn-copiar-enlace" data-enlace="{url}?utm_source=compartido&amp;utm_medium=copiar_enlace">Copiar enlace</button>\n'
        "        </div>\n"
        f'        <figure><img src="{e(src_nota(n["foto"]))}" alt="{e(n["alt"])}" referrerpolicy="no-referrer" />'
        f'<figcaption>{e(n["pieVideo"])}</figcaption></figure>\n'
        '        <div class="texto-nota">' + "".join(f"<p>{e(p)}</p>" for p in parrafos) + "</div>\n"
        '        <div class="vitrina" data-espacio="nota"></div>\n'  # publicidad al final de la nota (vitrina.js)
    )
    if relacionadas:
        articulo += (
            '        <section class="seguir" aria-label="Seguir leyendo"><h2>Seguir leyendo</h2><div class="seguir-grilla">'
            + "".join(tarjeta_seguir(r) for r in relacionadas)
            + "</div></section>\n"
        )
    articulo += '        <a class="volver" href="/" style="margin-top:2rem">← Volver a la portada</a>\n      '
    t, k = re.subn(
        r'(<article class="articulo">\n\s*).*?(</article>)',
        lambda m: m.group(1) + articulo + m.group(2), t, count=1, flags=re.S,
    )
    if k == 0:
        sys.exit("Plantilla: no encontré <article class=\"articulo\">")
    with open(os.path.join(NOTAS_DIR, n["id"] + ".html"), "w", encoding="utf-8") as f:
        f.write(t)


def actualizar_sitemap(nuevas):
    with open(SITEMAP, encoding="utf-8") as f:
        s = f.read()
    marca = "<priority>1.0</priority>\n  </url>\n"
    i = s.index(marca) + len(marca)
    bloques = "".join(
        f"  <url>\n    <loc>{SITIO}/notas/{n['id']}</loc>\n    <lastmod>{n['fecha_iso']}</lastmod>\n"
        "    <changefreq>weekly</changefreq>\n    <priority>0.8</priority>\n  </url>\n"
        for n in nuevas
    )
    s = s[:i] + bloques + s[i:]
    with open(SITEMAP, "w", encoding="utf-8") as f:
        f.write(s)


def actualizar_rapidas(nuevas):
    """Lectura rápida: las 4 notas más nuevas (no destacadas), con un adelanto corto que invita a abrir la nota."""
    with open(INDEX, encoding="utf-8") as f:
        txt = f.read()
    m = re.search(r"const LECTURA_RAPIDA = \[\n", txt)
    if not m:
        print("Aviso: no encontré LECTURA_RAPIDA; no se actualizó")
        return
    fin = txt.index("\n    ]", m.end())
    viejas = re.findall(r'nota: "([^"]+)",\s*titulo: ("(?:[^"\\]|\\.)*"),\s*texto: ("(?:[^"\\]|\\.)*")', txt[m.end():fin])
    def adelanto(t, lim=110):
        t = re.sub(r"<[^>]+>", "", t).strip()
        if len(t) <= lim:
            return t
        return t[:lim].rsplit(" ", 1)[0].rstrip(",;:.") + "…"
    items = [(n["id"], json.dumps(n["titular"], ensure_ascii=False), json.dumps(adelanto(n["bajada"]), ensure_ascii=False))
             for n in nuevas if not n.get("destacada")]
    usados = {i[0] for i in items}
    items += [v for v in viejas if v[0] not in usados]
    items = items[:4]
    cuerpo = "".join(f'      {{\n        nota: "{a}",\n        titulo: {b},\n        texto: {c}\n      }},\n' for a, b, c in items)
    txt = txt[:m.end()] + cuerpo.rstrip(",\n") + "\n" + txt[fin + 1:]
    with open(INDEX, "w", encoding="utf-8") as f:
        f.write(txt)


def portada_estatica():
    """Escribe la portada ya armada en el HTML (para Google y vistas previas). Si falta node, avisa y sigue."""
    import shutil
    import subprocess
    if not shutil.which("node"):
        print("Aviso: no está node; la portada estática no se actualizó")
        return
    subprocess.run(["node", os.path.join(RAIZ, "herramientas", "portada_estatica.js")], check=True)


def validar(n):
    req = ("id", "categoria", "fecha", "fecha_iso", "foto", "alt", "pieVideo", "titular", "bajada", "cuerpo")
    for k in req:
        if not n.get(k):
            sys.exit(f"Nota {n.get('id', '?')}: falta el campo {k}")
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", n["id"]):
        sys.exit(f"id inválido: {n['id']} (solo minúsculas, números y guiones)")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", n["fecha_iso"]):
        sys.exit(f"fecha_iso inválida en {n['id']}")
    if not isinstance(n["cuerpo"], list) or len(n["cuerpo"]) < 3:
        sys.exit(f"cuerpo de {n['id']} debe ser una lista de párrafos")


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    with open(sys.argv[1], encoding="utf-8") as f:
        nuevas = json.load(f)
    if not isinstance(nuevas, list) or not nuevas:
        sys.exit("El JSON debe ser una lista con al menos una nota")
    ids = [n.get("id") for n in nuevas]
    if len(set(ids)) != len(ids):
        sys.exit("Hay ids repetidos en el JSON")
    import datetime
    from zoneinfo import ZoneInfo
    ahora = datetime.datetime.now(ZoneInfo("America/Argentina/Buenos_Aires")).replace(microsecond=0)
    for n in nuevas:
        validar(n)
        n["_publicado"] = ahora.isoformat() if n["fecha_iso"] == ahora.date().isoformat() else n["fecha_iso"]
    total = actualizar_index(nuevas)
    portada = portada_actual()
    for n in nuevas:
        rel = [r for r in portada if r["id"] != n["id"]][:3]
        crear_pagina(n, rel)
    actualizar_sitemap(nuevas)
    actualizar_rapidas(nuevas)
    portada_estatica()
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import feeds
        feeds.main()
        import secciones
        secciones.main()
    except Exception as e:  # el feed y las secciones no deben frenar la publicación
        print("Aviso: no se actualizaron los feeds o las secciones:", e)
    print(f"OK: {len(nuevas)} notas publicadas. Portada: {len(portada)} notas (antes {total}).")


if __name__ == "__main__":
    main()
