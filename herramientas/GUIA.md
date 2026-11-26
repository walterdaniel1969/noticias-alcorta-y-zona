# Guía para publicar una tanda de noticias

Portal: https://noticiasalcortayzona.com (Cloudflare Pages, se publica solo al hacer push a `main`).
Repositorio: walterdaniel1969/noticias-alcorta-y-zona.

## 1. Qué publicar

- **4 notas por tanda**, de las últimas 24 horas (como máximo 48 h si la noticia es de Alcorta).
- Prioridad: **Alcorta** > **la zona** (Venado Tuerto, Firmat, Bigand, Máximo Paz, Peyrano, Elortondo,
  Melincué, Carreras, Wheelwright, Arminda, Pavón Arriba, Santa Teresa, Villa Constitución, Casilda,
  Rosario y el sur de Santa Fe) > **Provincia** > **Nación** > **Internacional** (solo si es muy relevante
  o tiene vínculo con la región). Variá las categorías dentro de la tanda.
- Fuentes habituales (en orden de uso): Región 360, Uno Santa Fe, El Correo de Firmat, VGG Noticias,
  La Capital, Radio Líder Bigand 90, Comuna de Alcorta, La Cima (Alcorta), Gobierno de Santa Fe
  (santafe.gob.ar), Gobierno Nacional, La Voz de Casilda, Info Más Noticias, Rosario3, Telefe Santa Fe.
- **No repetir**: antes de elegir, revisá los títulos de `notas/*.html` (los ids y el `<title>`) y las
  notas de `index.html`. Si el tema ya está publicado, solo vale si hay un dato nuevo importante.
- Evitá notas sobre menores identificables, víctimas de delitos sexuales o suicidios.

## 2. Cómo escribir

- Redactá **con palabras propias**. No copies párrafos de la fuente. Las citas textuales, cortas
  (menos de 15 palabras) y entre comillas « ».
- Nombrá la fuente en el primer párrafo ("informó Región 360").
- Formato del objeto (ver `herramientas/publicar.py`):
  - `id`: slug corto en minúsculas con guiones, único.
  - `categoria`: una de Alcorta, Región, Policiales, Provincia, Nación, Internacional, Deportes,
    Cultura, Economía.
  - `fecha`: "Jueves 26 de noviembre de 2026" (día de la semana con mayúscula). `fecha_iso`: "2026-11-26".
  - `titular`: informativo, 12–22 palabras, con la localidad si es regional ("Venado Tuerto: ...").
  - `bajada`: 1–2 oraciones con el dato clave que no está en el titular.
  - `cuerpo`: 4–6 párrafos. El primero arranca con "Localidad, D de mes de AAAA — ...". Después,
    siempre estas tres líneas finales:
    1. la fecha ("Jueves 26 de noviembre de 2026.")
    2. "📰 Nota completa y audio en noticiasalcortayzona.com (link en bio)"
    3. hashtags (4–6) terminando en #NoticiasAlcorta
  - `pieVideo`: "Descripción breve. Foto: <autor u origen>. Fuente: <medio>, D de mes de AAAA."

## 3. Fotos

- **Preferí fotos sin logos ni marcas de agua**: fotos oficiales (Gobierno de Santa Fe, municipios,
  comunas, MPA, policía, clubes) o fotos originales que el medio publica sin marca.
- **Nunca recortes, tapes ni edites** un logo o marca de agua de otro medio. Si la única foto tiene
  logo, elegí otra noticia o buscá la foto oficial del mismo hecho.
- Evitá capturas de TV con zócalos o el logo del canal, y fotos de stock con marca de agua.
- Usá la URL absoluta de la imagen (`og:image` o la imagen principal de la nota) en `foto`.
  Debe ser .jpg/.jpeg/.png/.webp y no una miniatura de 150 px.
- Siempre dar crédito en `pieVideo` ("Foto: Gobierno de Santa Fe", "Foto: gentileza, vía Región 360").

## 4. Publicar

```bash
python3 -I herramientas/publicar.py /ruta/notas.json   # agrega a portada, crea notas/<id>.html y sitemap
git add -A && git commit -m "Tanda DD/MM HH:MM: tema1, tema2, tema3, tema4" && git push
```

El JSON va **fuera** del repositorio (por ejemplo en /tmp). El script mantiene la portada con la misma
cantidad de notas: saca las más viejas (sus páginas en `notas/` quedan).

## 5. Cotizaciones (en la misma tanda)

Bloque `<!-- COTIZACIONES DEL DÍA -->` de `index.html`. Actualizá los valores solo si hay datos nuevos:
- Dólar oficial, blue y MEP (venta y compra) desde https://dolarapi.com/v1/dolares
  (oficial = "oficial", blue = "blue", MEP = "bolsa"). Formato argentino: $1.630 / $1.688,70.
- Pizarra Rosario (soja, maíz, trigo, $ por tonelada) del último día hábil (Bolsa de Comercio de
  Rosario / Cotizaciones de Pizarra MAGyP).
- Actualizá el texto de `cotizaciones-pie` con las fechas reales de cada dato. No inventes valores:
  si no encontrás un dato, dejá el anterior y su fecha.

## 6. Farmacia de turno

`FARMACIAS_TURNO` en `index.html` tiene el cronograma de **noviembre 2026** solamente. No lo
inventes: el cronograma de cada mes lo pasa el dueño del portal.
