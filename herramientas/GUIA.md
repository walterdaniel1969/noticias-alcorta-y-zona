# Guía para publicar una tanda de noticias

Portal: https://noticiasalcortayzona.com (Cloudflare Pages, se publica solo al hacer push a `main`).
Repositorio: walterdaniel1969/noticias-alcorta-y-zona.

## 0. Verificar antes de publicar — OBLIGATORIO en cada nota (pedido del dueño, 30/12/2026)

Vale para todas las notas que buscan y arman los agentes (guardias y tanda), primicias incluidas. Manda sobre cualquier
otra regla de esta guía. Es parte de hacer la noticia y lleva segundos; el dueño no tiene que descubrir los errores.

1. **Leé la fuente completa.** Nunca escribas solo con el título y la bajada. Si WebFetch no abre la página, buscala con
   WebSearch y abrí el resultado; si tampoco, abrila con el navegador en la nube (`mcp__remote-browser__...`, si está
   disponible: no es el navegador del dueño; La Cima abre así) o buscá otro medio que cuente el mismo hecho. Respetá los
   muros de pago y los bloqueos: ahí se pasa a otra fuente.
2. **La foto es de esa noticia** (sección 3). La nota original casi siempre la tiene: mirala entera, no solo el título.
3. **Antes del push y de Metricool** corré `python3 -I herramientas/revisar.py <id>` y mirá con Read la imagen que deja en
   `/tmp/revisar-<id>.jpg` (foto, placa y cuadros del Reel). Contestate: ¿lo que se ve es de esta noticia? ¿el lugar, las
   personas y los carteles son los correctos?
4. **Compará el texto con la fuente**: nombres, cargos, números, fechas y lugares iguales; nada que la fuente no diga (ni
   frases de relleno como «un reclamo habitual en la zona»).
5. **Si algo no coincide, corregilo y volvé a mirar** antes de publicar. Nunca publiques sabiendo que algo está mal, ni lo
   resuelvas aclarándolo en el pie o en el registro.
6. En el registro sumá «verificada: foto y texto» solo si hiciste estos pasos.

7. **Si la foto no se puede bajar desde la terminal, NO es motivo para no publicar (31/12/2026).** Poné la URL de la foto en el
   JSON y publicá la nota en el portal; GitHub baja la foto y arma la placa o el Reel en unos 3 a 5 minutos (`git pull`). Ahí
   corré `revisar.py`, mirá la imagen y recién entonces mandala a redes. Si la foto resulta de otra persona, de otro hecho o con
   el logo de otro medio, cambiala enseguida también en el portal.
8. **Agenda, trámites y avisos útiles sin foto real** (fiestas, inscripciones, turnos): imagen propia solo con los datos (qué, día,
   hora, lugar), sin dibujos de IA. Ejemplo: la nota de los Reyes Magos del 31/12/2026. No se dejan sin publicar por falta de foto.
9. **La Cima**: abrí exactamente `https://lacimaimagen.com.ar/` (con https y sin www; las otras formas entran en un bucle).
10. **Al dueño se le avisa solo lo que se publicó.** Nada de mensajes para contar lo que no se pudo: eso va al registro y se
   resuelve en la vuelta siguiente. Única excepción: una red desconectada, una sola vez.

## 1. Qué publicar

- **8 notas por tanda** (hay 3 tandas por día: 6:21, 11:21 y 18:21, antes de los picos de lectura de la
  mañana, el mediodía y la noche), de las últimas 24 horas (hasta 72 h si la noticia es de Alcorta: ver 1 bis).
  Si no hay 8 que valgan la pena, publicá menos. Poné primero las de Alcorta y la zona.
- Prioridad: **Alcorta** > **la zona** (Venado Tuerto, Firmat, Bigand, Máximo Paz, Peyrano, Elortondo,
  Melincué, Carreras, Wheelwright, Arminda, Pavón Arriba, Santa Teresa, Villa Constitución, Casilda,
  Rosario y el sur de Santa Fe) > **Provincia** > **Nación** > **Internacional** (solo si es muy relevante
  o tiene vínculo con la región). Variá las categorías dentro de la tanda.
- Fuentes habituales para la zona y el resto (en orden de uso): Región 360, Uno Santa Fe, El Correo de
  Firmat, VGG Noticias, La Capital, Radio Líder Bigand 90, Gobierno de Santa Fe (santafe.gob.ar),
  Gobierno Nacional, La Voz de Casilda, Info Más Noticias, Rosario3, Telefe Santa Fe.

### 1 bis. Alcorta primero: revisión obligatoria en CADA tanda

Lo de Alcorta es lo que nadie más publica y lo que más le importa al portal. Antes de buscar el resto,
revisá siempre estas fuentes del pueblo, en este orden, y leé completa cada nota que encuentres:

1. **La Cima / Radio Imagen 106.7** (radio y portal de Alcorta): https://lacimaimagen.com.ar/ —
   la fuente local principal. Las notas son `https://lacimaimagen.com.ar/index.php?s=nota&id=N`
   (el `id` más alto es la más nueva). La portada no muestra fechas: confirmá que el tema sea nuevo
   comparándolo con lo ya publicado. Nombrala como «informó La Cima / Radio Imagen».
2. **Comuna de Alcorta**: la web https://www.alcorta.gob.ar/novedades.php está sin actualizar desde julio
   de 2024 (miralá igual, por si vuelve a usarse). La comuna publica en Facebook («Comuna de Alcorta Página
   Oficial»), que no se puede leer desde acá. Para anuncios comunales buscá con WebSearch «Comuna de Alcorta»
   + el tema, y revisá La Cima / Radio Imagen, que suele levantar los comunicados de la comuna.
3. **La Capital, etiqueta Alcorta**: https://www.lacapital.com.ar/alcorta-a1004991.html
4. **WebSearch** con «Alcorta Santa Fe» y con «Alcorta» + hoy / ayer, y en las fuentes de la zona
   (Región 360, El Correo de Firmat, Radio Líder Bigand 90), que a veces cubren Alcorta.
   Otras radios del pueblo (Play FM 94.9, Radio Endecha FM 100.1) no tienen web de noticias.

Reglas para Alcorta:
- **Publicá todo lo nuevo de Alcorta que valga la pena**, aunque sea chico (obras, la comuna, clubes,
  escuelas, SAMCo, bomberos, policiales, eventos, vecinos). Para Alcorta se aceptan notas de hasta
  **72 horas** si el portal todavía no las tiene. Van primeras en la tanda y con categoría Alcorta
  (o Deportes / Policiales si corresponde, pero con «Alcorta:» al principio del título).
- Si de Alcorta no hay nada nuevo, no inventes ni estires: completá la tanda con lo demás.
- **Cuidado con los repetidos**: el mismo hecho suele salir en varias fuentes con títulos distintos.
  Antes de publicar una de Alcorta, buscá en los títulos ya publicados la calle, el lugar o las
  personas del hecho (por ejemplo «San Martín» + «incendio»). Si ya está, solo vale como nota nueva
  si hay un dato nuevo importante.
- **Y también todo lo demás**: Alcorta va primero, pero la tanda se completa con la zona, la provincia,
  el país y lo internacional como siempre, sin bajar la cantidad de notas.
- **No repetir**: antes de elegir, revisá los títulos de `notas/*.html` (los ids y el `<title>`) y las
  notas de `index.html`. Si el tema ya está publicado, solo vale si hay un dato nuevo importante.
- Evitá notas sobre menores identificables, víctimas de delitos sexuales o suicidios.

### 1 ter. Historias con gancho (misterios, curiosidades, vecinos)


La nota «Misterio en la Ruta Provincial 90» (dama de blanco, dic 2026) fue la más leída del portal por
lejos: más de 240 lectores en un día, casi todos desde Facebook. En cada tanda buscá también (WebSearch)
historias locales llamativas de Alcorta y la zona: apariciones y leyendas de ruta, luces u objetos
extraños en el cielo, hallazgos raros en el campo, animales insólitos, vecinos con historias fuera de lo
común, videos virales grabados en la zona. Si hay una nueva, entra en la tanda (con «Alcorta:» o la
localidad al principio del título) y en las placas de redes.
- Contalas como relato de lo que dicen los vecinos o testigos («asegura», «según contó»), sin afirmar
  que lo sobrenatural es real ni burlarse del testigo. Sumá, si existe, la explicación posible.
- Nunca inventes testigos, fotos ni datos. Solo historias publicadas por una fuente o contadas por un vecino.
- No las uses si hay una tragedia reciente con víctimas: no se le atribuye un choque o una muerte a un mito.
- **Solo casos actuales y primero la zona sur cercana (pedido del dueño, 23/12/2026):** ver las dos reglas de la sección 13 («Misterios: el motor del portal»). Nada de casos de 1960 o más viejos, ni leyendas o crímenes históricos.
- **Zona ampliada (pedido del dueño, 18/12/2026; ahora solo si no hay casos actuales de la zona sur):** los misterios pueden ser de todo el país, con el título «Misterios argentinos: …» (categoría Nación). Antes de elegir uno, revisá que no esté publicado (títulos de `notas/`) ni programado (`herramientas/programadas/`).
- **Además de la placa, hacé un Reel** (pedido del dueño, 18/12/2026: los misterios y lo paranormal son lo que mejor anda). Con la foto real de la nota armá un guion en `herramientas/redes/guiones/reel-misterio-<tema>.json` (categoría "Misterios de la zona", 5 escenas de 4,5 s con la misma foto y carteles lugar/dato/capitulo/cita, `subtitulos: false`, `musica: "auto"`; ver `reel-misterio-hamacas-firmat.json`) y agregalo a `cola.json` con id `reel-misterio-<tema>`, `guion` y `sin_subtitulos: true`. Se publica como Reel (IG + FB + TikTok) al instante, apenas está listo, igual que las placas (sección 7, punto 4).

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

- **Siempre fotos reales del hecho.** Pedido del dueño (29/11/2026): **no usar ilustraciones,
  dibujos ni imágenes generadas** (nada de placas armadas en `img/`). Si una noticia no tiene
  ninguna foto real que se pueda usar, elegí otra noticia.
- **Nunca una foto de otro lugar, otra persona u otro hecho, ni aclarándolo en el pie** (30/12/2026: los nichos del cementerio
  salieron con una foto del Tiro Federal). Buscá la foto en este orden: 1) la nota original, abierta por todos los caminos de
  la sección 0; 2) otro medio o la página oficial con el mismo hecho; 3) una foto de archivo **del mismo lugar, institución o
  persona de la que habla la nota** (el mismo cementerio, el mismo club, el mismo funcionario), con «Foto de archivo» en el pie.
  No sirven: la foto de otro caso policial, de otro accidente, de otra calle o de otro pueblo. Si no aparece ninguna, no
  completes con cualquiera: seguí con otra nota, anotala como pendiente en el registro y la próxima guardia vuelve a buscar.
- Si no podés abrir la foto para revisarla: las fotos oficiales (Gobierno de Santa Fe, municipios,
  comunas, Fiscalía, MPA, policía) se pueden usar igual. Las de medios revisalas en la placa que
  genera GitHub Actions (`redes/<id>.jpg`, después de `git pull`): si se ve un logo de otro medio,
  cambiá la foto de la nota.
- Las fotos de santafe.gov.ar no se descargan desde GitHub Actions: en la nota sirven, pero la
  placa falla. Para la placa de una nota de la zona con foto del Gobierno, poné en `cola.json`
  otra foto real del mismo hecho (municipio, comuna, medio sin logo) o no la mandes a redes.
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
`publicar.py` también deja la portada ya armada dentro de `index.html` (para Google y las vistas
previas). Después del push, GitHub Actions ("Fotos en el portal") guarda una copia de cada foto
externa en `img/notas/<id>.jpg` y cambia las referencias solo; no hay que hacer nada.
También genera solo el audio "Escuchar noticia" de cada nota nueva ("Audios de las notas", voz Piper
es_AR) y le agrega el reproductor a su página. Como estos procesos suben cambios al repositorio, si
el `git push` de la tanda es rechazado, hacé `git pull --rebase` y volvé a empujar. Si el `pull --rebase`
da conflicto (por ejemplo en `index.html`, porque el dueño cargó una nota a mano en ese momento), hacé
`git rebase --abort`, `git fetch origin main`, `git reset --hard origin/main` y volvé a correr `publicar.py`
con tu mismo JSON (tus fotos y tu JSON están fuera del repo, así que no se pierde nada); después commit y push.

**Vía rápida para lo que manda el dueño en el chat (21/12/2026) — PRIMERO ESTO, antes de leer el resto de la guía:**
no clones el portal (pesa casi 1 GB y tarda más de un minuto). Usá la rama `buzon`, que baja en segundos:
`git clone -q --depth 1 --single-branch -b buzon https://github.com/walterdaniel1969/noticias-alcorta-y-zona buzon`,
armá `nota.json` con el texto del dueño tal cual (solo le agregás titular y bajada) y corré
`python3 buzon/subir.py nota.json foto`. El proceso "Primicias al instante" la publica solo.
El archivo puede ser una **foto o un video** (mp4): si es video, `subir.py` saca solo la foto (segundo `"segundo"`
de la nota, 0.5 si no se pone) y el video entra en la nota en el mismo paso. **No agregues el video después a mano**: choca
con «Fotos en el portal» (pasó el 21/12). Alcanza con `titular`, `parrafos` y `redes`; lo demás lo completa solo.
**Carril directo (22/12/2026):** apenas `subir.py` termina, `portal.js` muestra la primicia en la portada (franja «Recién publicada»)
y abre el link de la nota completa, leyéndola de la rama `buzon`, sin esperar a Cloudflare (cada publicación tarda ~75 s y van en fila).
No esperes el deploy para avisarle al dueño: con `EN CAMINO` ya se ve.
**Redes (27/12/2026, lo que manda el dueño es primicia: placa común, sin demorar):** si mandó una foto, `subir.py` publica la nota en el portal y a los
2–3 segundos imprime `PLACA <link>`: programá esa placa en IG + FB + TikTok (POST). Si no aparece `PLACA`, usá el link `MEDIA`. Solo si el dueño pide
Reel para esa nota, poné `"reel": true` en `nota.json` (con `"titular_corto"` y `"carteles"`) y usá el link `REEL` (unos 40 s).
Si mandó un video, va el link `MEDIA`, que sirve al instante: programalo en Metricool para el minuto siguiente en IG + FB (y TikTok si hay cupo). En ese caso `"redes": false`,
así no se genera además una placa repetida. No le preguntes al dueño si va a redes: va siempre, salvo que diga que ya la subió.
**Orden obligatorio (pedido del dueño, 21/12/2026): portal y redes a la vez, al instante.** Corré `subir.py` y enseguida programá
las redes con el link `MEDIA`, en el minuto más cercano que acepte Metricool. Sin preguntas, sin mandarle links ni borradores y sin
mirar el video, leer más guía ni revisar antes. Al final, un solo aviso corto: «Publicada en el portal y en las redes, HH:MM».
Decí solo lo que está confirmado; si algo falló, avisá qué falta.

**Notas que manda el dueño (texto/capturas por WhatsApp) — SALEN AL INSTANTE (pedido del dueño, 15/12/2026):**
cuando el dueño manda una nota para el portal (y siempre que diga «primicia»), es para publicarla YA, para no
perder la primicia. No esperes a confirmarla con otros medios antes de publicar (se puede buscar después).
Orden: publicar la nota (si dice «primicia», `destacada: true`) → push → cola de redes → apenas esté la placa,
programarla en IG + FB + TikTok **a 2–3 minutos de ese momento** (la primera hora libre posible, aunque haya
otras publicaciones cerca; sin tope diario ni separación de 1 hora). Nunca la dejes para un horario de más tarde.

**Notas cargadas a mano por el dueño:** las carga desde https://noticiasalcortayzona.com/cargar (página
privada). Las publica solo GitHub Actions ("Nota manual", `herramientas/publicar_manual.py`). Cuentan como
ya publicadas: no las repitas ni las edites.
`publicar.py` pone en cada nota la hora real de publicación (hora argentina) y actualiza solo el
feed RSS (`feed.xml`) y el mapa de noticias para Google News (`sitemap-noticias.xml`, notas de los
últimos 2 días) con `herramientas/feeds.py`. "Fotos en el portal" además hace una copia WebP más
liviana de cada foto y la muestra en la nota con `<picture>`, ancho y alto (el JPG queda para las
vistas previas, placas y Metricool). No hay que hacer nada a mano.
La **tapa** de la portada muestra las 5 notas más nuevas, quietas: la primera grande y las otras 4 al
costado (abajo en el celular). Si alguna tiene `destacada: true`, entra primera. No hace falta marcar ninguna.
Las notas de categoría **Alcorta** (y las `ultimoMomento: true`) llevan aviso al celular de los
suscriptos: lo mandás vos en el paso 7 bis (sección 7). Usá la categoría Alcorta solo para notas de
Alcorta de verdad.
El `cuerpo` del JSON sigue llevando al final la fecha, "📰 Nota completa y audio en ... (link en bio)" y
los hashtags (sirven para Instagram), pero `publicar.py` no los pone en la página web de la nota.
Todas las páginas tienen arriba el menú de secciones (`<nav class="menu-secciones">`) y el encabezado
compacto en el celular (`<style id="ajustes-portal">`): lo pone `herramientas/mejoras_paginas.py`
y las notas nuevas lo heredan de la plantilla. No lo saques.

## 5. Cotizaciones (automáticas)

Las actualiza solo GitHub Actions ("Cotizaciones", `herramientas/cotizaciones.py`) cada hora de 9 a 19
de lunes a viernes: dólar oficial, blue y MEP desde DolarApi y pizarra de Rosario (soja, maíz, trigo)
desde la Cámara Arbitral de Cereales de la BCR, con las fechas reales en el pie. **En las tandas no
hay que tocar el bloque COTIZACIONES DEL DÍA.** En el registro poné "cotizaciones: automáticas".

### 5 bis. Quinielas (automáticas)

GitHub Actions ("Quinielas", `herramientas/quinielas.py`) actualiza cada 30 minutos, de lunes a sábado de
10:30 a 22:00, los números a la cabeza de Santa Fe, Ciudad (ex Nacional), Provincia y Córdoba (Previa,
Primera, Matutina, Vespertina y Nocturna), desde el monitor de loterías de LA NACION. Escribe
`quinielas.json` (lo lee el bloque QUINIELAS de la portada) y la página `/quinielas` (últimos 7 días).
**En las tandas no hay que tocar el bloque QUINIELAS de `index.html` ni esos dos archivos.**

## 6. Farmacia de turno

`FARMACIAS_TURNO` en `index.html` tiene los cronogramas por mes (claves "AAAA-MM"): noviembre y
**diciembre 2026**. No lo inventes: el cronograma de cada mes lo pasa el dueño del portal; se agrega
como una clave nueva.

## 7. Redes: placas y Reels de las notas de Alcorta y la zona

> **PRIMICIA = PLACA COMÚN AL INSTANTE. EL RESTO DE LAS NOTICIAS = REEL (pedidos del dueño, 27/12/2026). Esto manda sobre lo de abajo.**
> - **Primicia** es todo lo que manda el dueño por el chat y todo lo urgente que encuentra la guardia (choques, incendios, policiales, alertas,
>   cortes, fallecimientos, anuncios y resultados de último momento). En `cola.json` lleva `"primicia": true`: `generar.py` hace solo la placa
>   (menos de 1 segundo) y se publica ya, sin armar ni esperar el Reel. No se publica después el Reel de la misma nota. Ante la duda, es primicia.
> - **El resto** (tanda de la mañana, obras, agenda, historias de vecinos, curiosidades, información útil, debate) va como Reel, así:
>
> El dueño quiere en las noticias el mismo formato animado de los Misterios (el de las hamacas de Firmat): apertura,
> pin del lugar, titular con palabra resaltada, carteles, música y cierre.
> - `python3 -I herramientas/redes/generar.py` arma la placa y **el Reel** de cada nota de `cola.json` (35–40 s por nota;
>   dale 5 minutos de timeout). Imprime `REEL <link>` y lo guarda en `hechas.json` como `"reel"`. El video se sube solo a la rama
>   `reels`, que guarda los últimos 8: **programalo enseguida** (Metricool se queda con su copia). No lo agregues a main.
> - En `cola.json` sumá siempre, además de lo de siempre: `"titular_corto"` (hasta 70 letras, con «Localidad: ») y
>   `"carteles"` (3, con los datos más fuertes de la nota). Estilos: `{"estilo":"dato","valor":"686","etiqueta":"jóvenes viajaron gratis"}`
>   (etiqueta hasta 30 letras), `{"estilo":"capitulo","titulo":"Quedó atrapado","subtitulo":"Usaron herramientas de rescate"}` (título hasta 24 letras,
>   subtítulo hasta 38), `{"estilo":"texto","texto":"..."}` (hasta 100 letras) y `{"estilo":"cita","texto":"...","autor":"..."}` (solo frases
>   textuales de la fuente). Todo tiene que estar en la nota: nada inventado. Sin `carteles`, salen solos de la bajada.
>   Si hay más fotos reales del hecho, `"fotos": ["url", ...]`.
> - Se publica en Instagram, Facebook y TikTok como Reel (punto 4: `REEL`, `utm_medium=reel`, TikTok con `autoAddMusic` false), con la `media` = el
>   link `REEL`. En Facebook, el link de la nota va en el texto **y también en `firstCommentText`**.
> - Una sola publicación por nota y por red: no publiques además la placa. **La placa sola** (`redes/<id>.jpg`) queda para cuando el
>   Reel falle (no frenes la noticia) y para los avisos necrológicos, que van con `"formato": "placa"`. Farmacia, quinielas, recomendados y
>   publicidad siguen como estaban.

Solo para notas de **Alcorta y la zona** (categoría Alcorta, o Región / Policiales / Deportes / Cultura
de una localidad de la zona listada en la sección 1). Las de Provincia, Nación e Internacional NO van.

1. Después de publicar la tanda, agregá esas notas a `herramientas/redes/cola.json` (lista JSON) con:
   `id`, `categoria`, `fecha`, `titular`, `bajada`, `foto` (la misma URL de la nota) y, solo si la nota
   tiene un video propio en el repo (`video/...mp4`), `video`. Commit + push.
2. GitHub Actions ("Placas para redes") genera `redes/<id>.jpg` (placa 1080×1350) o `redes/<id>.mp4`
   (Reel) y hace commit solo. Tarda ~2 min, y Cloudflare publica 1–2 min después.
   Los Reels salen con la **plantilla Premium** (`herramientas/redes/reel_premium.py`). Para editar un
   video desde tomas crudas (varios videos y fotos), en vez de `video` poné `guion` con la ruta a un
   JSON de escenas (formato al principio de `reel_premium.py`: tomas, carteles "capitulo", "dato",
   "cita" o "lugar" y transiciones). Si el video ya trae texto propio, agregá `"sin_subtitulos": true`.
3. Esperá ~5 min y comprobá que exista https://noticiasalcortayzona.com/redes/<id>.jpg (o .mp4) con
   WebFetch. Mirá también `herramientas/redes/hechas.json` (git pull): si una nota tiene `error`, no se
   publica en redes.
4. Programá cada una en Metricool con `createScheduledPost` (blogId "7966830", autoPublish true).
   Son **dos publicaciones a la misma hora**: una con provider instagram y otra con provider facebook,
   porque llevan textos distintos (Facebook lleva el link directo a la nota; Instagram no admite links):
   - **Horario: AL INSTANTE (pedido del dueño, 20/12/2026: «sin demoras, sin programaciones, una noticia
     sobre la otra»).** Cada placa o Reel se publica apenas está lista, a la hora más cercana que acepte
     Metricool (2–3 minutos desde ahora), a cualquier hora del día, aunque haya otras publicaciones cerca.
     Sin repartir en horas pico, sin esperar horas en punto ni y media, sin separación entre placas y sin
     pasar nada para otro día. Si ese minuto exacto ya está ocupado, usá el minuto siguiente libre.
   - Foto: `instagramData {"type":"POST"}` / `facebookData {"type":"POST"}`.
     Video: `instagramData {"type":"REEL","showReelOnFeed":true}` / `facebookData {"type":"REEL"}`.
   - `media` (igual en las dos): ["https://noticiasalcortayzona.com/redes/<id>.jpg"] (o .mp4).
   - **Gancho para que entren a la nota (pedido del dueño, 23/12/2026).** Analytics muestra que casi nadie entra
     desde las placas de noticias comunes y sí desde los misterios: la gente entra cuando le queda una pregunta.
     En la placa y en las 2–3 líneas del texto contá **el hecho principal**, pero dejá para la nota el dato que
     la gente quiere saber: qué dijo la Comuna o la Policía, los detalles, cuándo y dónde, el video, la lista,
     cómo cobrar, qué pasó después. Ej.: «Choque en la Ruta 90 cerca de Alcorta: lo que se sabe del conductor 👉»,
     «Aumento de ANSES en enero: cuánto cobra cada uno 👉». **Nunca** inventes ni exageres (nada de «no vas a
     creer», ni prometer algo que la nota no tiene): el gancho tiene que cumplirse al abrir la nota.
   - Texto de **Instagram**:
     ```
     <emoji> <titular corto>
     <2–3 líneas propias con el dato clave>
     📰 Nota completa en noticiasalcortayzona.com (link en bio)
     Fuente: <medio>.
     #Localidad #Tema #NoticiasAlcorta
     ```
   - Texto de **Facebook**: el mismo, pero la línea del 📰 cambia por el link directo con UTM:
     ```
     📰 Nota completa: https://noticiasalcortayzona.com/notas/<id>?utm_source=facebook&utm_medium=post&utm_campaign=<id>
     ```
     y, en Facebook solamente, justo antes de los hashtags, la línea del canal de WhatsApp (pedido del
     dueño, 05/12/2026):
     ```
     📲 Seguí el canal de WhatsApp: https://whatsapp.com/channel/0029Vb9hbkbAO7RJG1RSPc3r
     ```
     (Instagram no lleva este link porque no admite links en el texto.)
     (en un Reel, `utm_medium=reel`). `shortener` en false.
   - **TikTok (@noticias.alcorta):** cada placa o Reel lleva además una **tercera publicación a la misma
     hora** con provider `tiktok`, la misma `media` y `tiktokData {"privacyOption":"PUBLIC_TO_EVERYONE",
     "title":"<titular corto, hasta 90 caracteres>","autoAddMusic":true}` (en un Reel, `autoAddMusic` false).
     TikTok no admite saltos de línea ni links: el texto va **en un solo párrafo**:
     `<emoji> <titular corto>. <1–2 oraciones con el dato clave>. Nota completa en noticiasalcortayzona.com (link en el perfil). Fuente: <medio>. #Localidad #Tema #NoticiasAlcorta`
     Solo si la marca tiene el TikTok del portal conectado (ver punto 5).
5. Antes de programar, confirmá con `getBrandSettings` que la marca 7966830 tenga facebookData e
   instagramData. Si no, no programes y avisá. Para TikTok, `tiktokData` tiene que ser la cuenta del
   portal (Metricool muestra su nombre: `Noticias Alcorta y Zona`, o el usuario `noticias.alcorta`): si falta,
   no programes en TikTok (sí en las otras); si es otra cuenta (por ejemplo `datoypico`), **no publiques en
   TikTok** y avisale al dueño que la marca quedó conectada a la cuenta equivocada.
6. **Sin tope propio en Instagram y Facebook (pedido del dueño, 20/12/2026).** Todas las placas y Reels que
   correspondan salen al instante en IG + FB. **TikTok sí tiene un límite que pone TikTok, no nosotros** (ver 7.7).
7. **Blindaje contra bloqueos (pedido del dueño, 20/12/2026: «tu obligación es evitarlo»).** Cada bloqueo hace
   que Metricool le mande mails al dueño («Es hora de publicar…», «Error al publicar…») para que publique a mano.
   Eso no puede pasar. Antes de programar en cada tanda o guardia:
   - **TikTok: máximo 12 publicaciones en cualquier ventana de 24 horas.** Comprobado el 20/12/2026: TikTok
     bloqueó la publicación número 17 de 24 h («too many posts via OpenAPI in the last 24 hours», límite
     orientativo de ~15 por creador según la API de TikTok) y Metricool le pidió al dueño subirla a mano.
     Contá las de TikTok (PUBLISHED o PENDING) entre 24 h antes y la hora a programar con `getScheduledPosts`
     (pedí tramos de 6–8 horas: con más, la respuesta es demasiado grande) y contá los providers `tiktok`.
     Si ya hay 12, esa placa va **solo a IG + FB**, sin TikTok (nunca la pases para más tarde). Con lugar
     limitado, TikTok es primero para Alcorta, la zona y los misterios; Nación y Provincia solo si sobra.
     Nunca más de 4 a TikTok en la misma hora (las ráfagas de 8 en 35 minutos, como el 20/12, gastan el cupo).
   - **Instagram: máximo 40 por API en 24 horas** (el límite de Meta es más alto; es margen de seguridad).
   - **Revisá los avisos de Metricool en Gmail** (`from:metricool newer_than:3h`). Si hay «too many posts»
     de TikTok: no mandes nada a TikTok hasta que pasen 24 h de ese error. Si hay «cuenta desconectada» o
     falta facebookData / instagramData en `getBrandSettings`: no programes en esa red (programarías posts que
     rebotan y le llegan como mails) y avisale al dueño **una sola vez** (mirá el registro: si ya se avisó
     de esa desconexión, no repitas). Si hay «no hemos podido procesar el pago»: avisale una vez.
   - **No avisar (pedido del dueño, 28/12/2026):** los correos de Metricool «Nuevo inicio de sesión» y
     «Verifica tu dirección de correo» (aunque digan Chrome - Windows o Reino Unido) y las publicaciones que el
     dueño carga directamente en Metricool (por ejemplo, textos en mayúsculas con otras fuentes) son del dueño:
     no son un problema ni una alerta, no se los menciones. Solo contá esas publicaciones para los cupos de 7.7.
   - Siempre `autoPublish: true` (con false, Metricool le manda al dueño el mail para publicar a mano).
   - Anotá en el registro cuántas TikTok había en las 24 h (ej.: «TikTok 9/12 en 24 h»).
   El portal vive de Facebook (84 % de las visitas llegan desde redes): cada nota de la zona tiene que estar
   en Facebook con su link apenas se publica en el portal.

### 7 quater. Volver a publicar los misterios que ya pegaron (pedido del dueño, 23/12/2026)

Los misterios no vencen y son lo que más trae lectores. **Una vez por día, en la guardia de las 20:40** (desde el 23/12 ya no hay tanda de las 18:21), elegí de
`herramientas/redes/republicar.json` el de más `vistas_mes` cuya `ultima` sea `null` o de hace **10 días o más**
(y cuya nota tenga al menos 7 días). Publicalo al instante en Facebook e Instagram (y TikTok si hay cupo según 7.7)
con la misma placa o Reel (`redes/<id>.jpg` o `.mp4`), pero con **texto nuevo**: otro gancho, arrancando por un
detalle distinto de la historia, por ejemplo «¿Lo viste? En la Ruta 8 dicen que…», y el link a la nota con
`utm_campaign=<id>-re`. Después actualizá `ultima` con la fecha de hoy (commit). Si una tanda o guardia publica un
misterio nuevo que en Analytics supera las 300 vistas en un día (el dueño lo pasa o se ve en la captura), agregalo
a la lista.

### 7 ter. Recomendados (links de afiliado de Mercado Libre)

Los productos los carga el dueño en https://noticiasalcortayzona.com/cargar-recomendados y quedan en
`recomendados.json` (links `meli.la` sacados del generador de Mercado Libre). **No agregues, cambies ni
inventes productos ni links**: usá solo los de esa lista que estén activos (sin `activo: false` y dentro de
`desde`/`hasta`). La web ya los muestra sola (3 al pie de cada nota, Servicios y `/recomendados`).

1. **Línea en Facebook (cada tanda).** Si una placa de la tanda encaja de verdad con un producto de la lista
   (ej.: calor o verano → ventilador o pileta; Navidad o fiestas → luces; campo, sequía o agua → bomba solar;
   jardín, poda o plazas → bordeadora), agregá al texto de **Facebook** de esa placa, justo antes de la línea del
   canal de WhatsApp: `🛒 Recomendado: <nombre corto del producto> (link de afiliado): <link>`.
   - Como máximo **2 por tanda**, uno por placa. Si no encaja ninguno, no pongas nada.
   - **Nunca** en Policiales, choques, muertes, enfermedades, tragedias ni notas de Alcorta sobre vecinos en
     problemas. Tampoco en Instagram ni TikTok (no admiten links).
2. **Placa semanal «Recomendados de la semana».** En la **primera tanda de cada lunes**, si `hechas.json`
   no tiene una placa `recomendados-...` de los últimos 6 días:
   - Elegí 4 productos activos (3 si no hay más), variados y de temporada, rotando los de la semana anterior.
   - Agregá a `cola.json`: `{"id": "recomendados-AAAA-MM-DD", "tipo": "recomendados", "fecha": "Lunes D de mes de AAAA",
     "titular": "Recomendados de la semana", "productos": ["id1", "id2", "id3", "id4"]}` (ids de `recomendados.json`).
     GitHub Actions arma `redes/recomendados-AAAA-MM-DD.jpg`; revisala como cualquier placa.
   - Programala como una placa más, de noche (19:00–22:30), en el primer
     día con lugar de los próximos 3. Textos:
     - Instagram: `🛒 Recomendados de la semana` / una línea por producto con nombre corto y precio /
       `Todos los links en noticiasalcortayzona.com/recomendados (link en bio)` / `Enlaces de afiliado: si comprás
       desde ahí, el portal recibe una comisión, sin costo extra para vos.` / `#Recomendados #Ofertas #NoticiasAlcorta`
     - Facebook: lo mismo, pero cada producto con su link `meli.la` y `https://noticiasalcortayzona.com/recomendados`
       en lugar de «(link en bio)»; sin la línea del canal de WhatsApp.
     - TikTok (si hay lugar): un solo párrafo con «Links en noticiasalcortayzona.com/recomendados (link en el perfil)»,
       «Enlaces de afiliado» y `tiktokData` con `"commercialContentThirdParty": true`.
3. **Canal de WhatsApp:** `/para-el-canal` muestra solo un mensaje «Recomendados» para copiar (no hay que hacer nada).
4. **Lista vieja:** si el producto más nuevo de `recomendados.json` tiene `alta` de hace más de 15 días, anotalo
   en el registro («recomendados: lista de hace N días, conviene revisar precios y stock») y avisale al dueño.
En el registro agregá `recomendados: N (ids de las placas donde se puso / placa semanal)`.

### 7 bis. Avisos al celular ("Último momento", OneSignal)

Después de comprobar que las notas nuevas responden en el sitio (y antes del registro), mandá un aviso
por cada nota nueva de categoría **Alcorta** o marcada `ultimoMomento: true`:

1. Leé `herramientas/redes/push_enviados.json`. No avises una nota cuyo id ya esté en `avisadas`.
   Contá los envíos de hoy (campo `dia`, hora argentina): **máximo 3 por día**. Si ya hay 3, no mandes
   y anotalo en el registro.
2. Mandalo con la herramienta de OneSignal `send_message`:
   - `app_id`: `22e7a8d1-2b3c-4780-9ee2-735407ceb41c`, `included_segments`: `["Total Subscriptions"]`
   - `headings`: `{"en": "📰 Noticias Alcorta y Zona", "es": "📰 Noticias Alcorta y Zona"}`
     (si es `ultimoMomento`: `"🔴 Último momento · Alcorta"`)
   - `contents`: el titular (hasta 150 caracteres), igual en `"en"` y `"es"`.
   - `url`: `https://noticiasalcortayzona.com/notas/<id>?utm_source=push&utm_medium=onesignal`
   - `ttl`: 21600; `extra`: `{"chrome_web_image": "<foto absoluta de la nota>",
     "chrome_web_icon": "https://noticiasalcortayzona.com/img/app/icono-192.png", "web_push_topic": "ultimo-momento"}`
   - `name`: `"Nota <id>"`; `data` y `custom_data`: `{}`.
   - Entre las 23:00 y las 8:00 no se manda al momento: poné `send_after` a las 08:30 de ese día
     (`AAAA-MM-DDT08:30:00-03:00`).
3. Agregá el id a `avisadas` y una entrada a `envios` (`{"id", "dia", "onesignal": <id devuelto>,
   "programado": <send_after o null>}`), commit y push junto con el registro.
4. Si OneSignal no responde o pide reconectar, no reintentes: anotalo en el registro
   ("avisos: no enviados, OneSignal desconectado") y avisale al dueño.
En el registro agregá `avisos: N (ids)`.

## 8. Registro

Al final de cada tanda agregá una línea a `herramientas/registro.txt` (y commitealo):
`AAAA-MM-DD HH:MM | notas: N (ids) | redes: N | cotizaciones: sí/no | observaciones`
Si no publicaste nada, igual dejá la línea explicando por qué.

## 9. Medición (Google Analytics)

- Todas las páginas cargan `/medicion.js` después del gtag. No lo saques de la plantilla
  (`notas/acrobatas-ice-libertad.html`) ni de `index.html`.
- Eventos: `leer_nota` (nota abierta dentro de la portada), `lectura_completa`, `clic_whatsapp`,
  `compartir` y `clic_anuncio`.
- Para medir un anuncio, agregale al enlace o al contenedor `data-anunciante="Nombre del comercio"`
  y, si querés, `data-ubicacion="portada"` / `"nota"` / `"lateral"`.
- Tráfico interno: abrir el sitio con `?no_medir=1` deja de medir ese navegador; `?medir=1` lo revierte.

## 10. Publicidad

- Los espacios están en `/vitrina.js` (lista `ANUNCIOS`): `portada-1`, `portada-2` y `nota`.
  Las imágenes van en `img/vitrina/`. Sin anuncio cargado, cada espacio muestra "Tu comercio, acá"
  con el WhatsApp del portal.
- Un anuncio también puede ser HTML animado (`html: "/vitrina/archivo.html"`, en la carpeta
  `vitrina/`), en proporción 4:1 en PC y 8:5 en celular. Con `demo: true` solo se ve abriendo
  el sitio con `?demo=1` (sirve para mostrarle ejemplos a posibles anunciantes).
- Con `tamano: "grande"` el espacio de ese anuncio HTML es más alto: 3:1 en PC y cuadrado (1:1) en celular.
  El HTML del anuncio tiene que adaptarse a esa medida (ver `vitrina/elverdazcoverde.html`).
- Los nombres son neutros a propósito (nada de "anuncio", "ads" ni "pub" en archivos, carpetas ni
  clases): los bloqueadores de anuncios de las PC los ocultan. Mantenelo así.
- Los scripts y estilos se cargan con `?v=<huella>` (lo pone `herramientas/versiones.py`, que corre solo en
  cada tanda y al subir un .js o .css). No lo saques ni lo escribas a mano.
- No saques los `<div class="vitrina" ...>` de `index.html` ni de la plantilla de notas, ni el
  `<script src="/vitrina.js">`. Los anuncios los carga el dueño del portal: no agregues ni cambies
  anunciantes en las tandas.

## 11. Links con UTM

- Los botones "Compartir por WhatsApp" y "Copiar enlace" ya agregan UTM solos
  (`utm_source=whatsapp&utm_medium=compartir` y `utm_source=compartido&utm_medium=copiar_enlace`);
  `publicar.py` los genera así en cada nota nueva. No los saques.
- Formato para cualquier otro link: `?utm_source=<red>&utm_medium=<formato>&utm_campaign=<id-de-la-nota>`
  (red: instagram, facebook, whatsapp, tiktok; formato: bio, historia, post, reel, perfil).

## 11. Control "todos ven lo mismo y actualizado"

- `python3 herramientas/control_portal.py --arreglar` revisa los archivos (aviso www → sin www, versiones
  `?v=` de los scripts, espacios de publicidad en portada y en cada nota, nombres neutros, `_headers`,
  `_redirects`, anuncios de `vitrina.js`) y corrige lo que puede. Corrélo antes del commit de cada tanda:
  tiene que terminar en "OK".
- `herramientas/control_vivo.js` abre el portal publicado con un navegador real (PC, con www y dentro de
  Instagram). Lo corre GitHub Actions (`.github/workflows/control.yml`) a las 7:07, 12:07 y 19:07.
- Las notas nuevas llevan `<div class="vitrina" data-espacio="nota"></div>` después del texto (lo pone
  `publicar.py`). No lo saques.

## 12. Extras para los lectores (portal.js)

- `/portal.js` (lo cargan todas las páginas) agrega: **El tiempo en Alcorta** (portada, arriba de la farmacia;
  datos de Open-Meteo), **"Hace 2 h"** en las notas de menos de un día (lee `horas.json`), el **buscador**
  (`/buscar`, lee `buscar.json`), **Lo más leído** (lee `mas-leidas.json`) y el bloque **"¿Viste algo?"** al
  final de las notas y de la portada (mandanos tu noticia por WhatsApp, canal de WhatsApp y favoritos de Google).
- `buscar.json`, `horas.json` y la página `buscar.html` los arma solo `herramientas/secciones.py` en cada tanda.
- `mas-leidas.json` lo arma GitHub Actions ("Lo más leído") cada 2 horas con Google Analytics; necesita los
  secrets `GA4_PROPIEDAD` y `GA4_CREDENCIALES` (ver `herramientas/mas_leidas.py`). Sin ellos, el bloque no aparece.
- El botón del canal de WhatsApp aparece cuando se pega el link del canal en `CANAL_WHATSAPP` (arriba de `portal.js`).
- `/para-el-canal` (privada: no está en el menú ni en Google) muestra las notas de las últimas 48 h listas para
  copiar y pegar en el canal de WhatsApp (las de Alcorta primero). La arma `secciones.py`; el contenido lo pone `portal.js`.

## 13. Guardia de primicias (pedido del dueño, 20/12/2026)

El dueño no tiene tiempo de buscar primicias y no quiere que el portal publique horas después que los demás.
Por eso, además de las 3 tandas, una tarea revisa las fuentes **cada hora, de 7:40 a 23:40**, y publica
**al instante** lo que sea nuevo y caliente. Reglas:

- **Noche (auditoría 21/12/2026):** la final Los Andes–Independiente del domingo a la noche salió recién el lunes
  a las 09:53. Por eso: la vuelta de las **00:40** revisa todo lo que se jugó o pasó a la noche, y la de las **07:40**
  mira **toda la noche (desde las 23:00)**, no solo las últimas 3 horas. Resultados de clubes de la zona: buscalos
  apenas termina el partido (Región 360, El Correo de Firmat, páginas de las ligas, búsqueda «<club> resultado hoy»).
- **Alcorta nunca se deja por falta de foto (auditoría 21/12/2026, corregido el 30/12/2026):** si no aparece la foto, se busca por
  todos los caminos de las secciones 0 y 3 (la mayoría de las veces está en La Cima) y, si no, se usa una de archivo del
  **mismo** lugar o institución de la nota. Ya no vale «cualquier foto de Alcorta».
- **Temporales (21/12/2026):** el granizo en Rojas y Florentino Ameghino lo encontró el dueño, no la guardia, porque la lista
  de lugares terminaba en el sur de Santa Fe. Con alerta o tormenta en curso, buscá en cada vuelta «granizo», «tornado» y
  «temporal» + hoy también en el **noroeste bonaerense** (Rojas, Colón, Pergamino, Junín, Ameghino, General Villegas), el
  **sudeste de Córdoba** y **Entre Ríos**: esas tormentas son primicia y llevan placa en redes.
- **La placa y el Reel los hace la propia guardia, en el momento (pedidos del dueño, 23 y 27/12/2026; primicia: placa; el resto: Reel; ver el recuadro de la sección 7).** Una foto sin la placa
  del portal no se reconoce en el muro y nos quita presencia, y esperar a GitHub tarda 3–8 minutos. Para notas
  con foto (no Reels): después de `publicar.py` y de agregar la nota a `herramientas/redes/cola.json`, corré
  `python3 -I herramientas/redes/generar.py` (con `"primicia": true` tarda 1 segundo; si no, unos 40 y además imprime el link `REEL`; deja `redes/<id>.jpg` y pasa la nota a
  `hechas.json`). Hacé la verificación de la sección 0 (`revisar.py`; además, sin logos de otros medios y título entero) y después hacé **un solo commit** con
  la nota, la placa, `cola.json` y `hechas.json`. Apenas está el push, publicá **Facebook e Instagram (y TikTok si
  hay cupo) a la vez** (primicia: la placa; el resto: el link `REEL`, o la placa si falló: https://raw.githubusercontent.com/walterdaniel1969/noticias-alcorta-y-zona/main/redes/<id>.jpg),
  con el link de la nota en Facebook. Los Reels (misterios, videos) los sigue haciendo GitHub porque necesitan
  ffmpeg y voz: para esos, Facebook sale primero con la foto y el link, y el Reel cuando esté. Si `generar.py`
  falla, no frenes: Facebook con la foto y el link, y la placa la hace GitHub.
- **PRIMERO EL VIGÍA (23/12/2026), para gastar menos y llegar antes.** GitHub revisa los medios de la zona **cada 5
  minutos** sin usar Claude (rama `vigia`) y anota lo nuevo de Alcorta y la zona (y los misterios) en
  `pendientes.json`. Al empezar cada vuelta: `git clone -q --depth 1 -b vigia https://github.com/walterdaniel1969/noticias-alcorta-y-zona vigia`
  (pesa casi nada) y leé `vigia/pendientes.json`: cada entrada trae fuente, título, link y si es de Alcorta,
  urgente o misterio. Mirá `vigia/estado.json`: si `ultima_revision` tiene más de 30 minutos, el vigía está
  caído y buscás a mano como antes.
  - **Si hay pendientes nuevos** (que el portal no tenga): esos van primero, Alcorta y urgentes adelante.
  - **Si no hay nada de la zona:** no recorras todas las fuentes de la zona a mano (ya las miró el vigía). Mirá
    solo nacionales (una pasada por Infobae últimas noticias) y misterios si en el día van menos de 3.
    Si tampoco hay nada, terminá **enseguida** («sin novedades»): así cada vuelta vacía gasta casi nada.
  - Recién si hay algo para publicar clonás el portal completo.
- **Horario (23/12/2026):** dos guardias por hora (a los :10 y a los :40, de 7 a 23, más la de las 00:40) y una
  sola tanda grande a las 6:21. La guardia de los :10 y la de los :40 trabajan igual; si una ya publicó un
  hecho, la otra no lo repite.
- **Ventana:** solo hechos de las **últimas 3 horas** que el portal todavía no tenga (revisá los `<title>` de
  `notas/*.html` y las notas de `index.html`; buscá por lugar y personas, no solo por título).
- **Qué es primicia** (en este orden): todo lo nuevo de **Alcorta**; en la zona (lista de la sección 1),
  accidentes y choques en rutas (33, 90, 8, 14, 18, 92, 93, 94), incendios, policiales y operativos,
  fallecimientos de vecinos conocidos, cortes de ruta, de luz o de agua, alertas del SMN para el sur de
  Santa Fe, suspensiones de eventos, resultados de los clubes de la Liga del Sur y la Liga Venadense;
  **Provincia y país (pedido del dueño, 20/12/2026: «las nacionales también, vamos muy por detrás»):** en cada
  vuelta, las **2 o 3 noticias más importantes de la última hora** a nivel provincial y nacional que el portal
  no tenga: anuncios del gobierno (medidas, decretos, DNU, cambios en el dólar, tarifas, jubilaciones, AUH,
  feriados, paros), datos económicos (inflación, dólar, Banco Central), hechos policiales o tragedias de
  alcance nacional, catástrofes y alertas, fallos judiciales fuertes, muertes de famosos, y el fútbol grande
  (Selección, Central y Newell's). Hay que estar **a la par de los grandes medios**, no horas después.
  Placa en redes solo para las de mucho impacto en la gente (dólar, tarifas, jubilaciones, paro, feriado,
  tragedia, Selección, Central/Newell's); el resto va solo al portal.
  Lo que no es urgente (agenda, obras, actos, anuncios) **no** es para la guardia: queda para la tanda.
- **Fuentes a revisar en cada vuelta**, rápido y en este orden:
  1. Alcorta: La Cima / Radio Imagen (https://lacimaimagen.com.ar/, el `id` más alto es lo más nuevo) y
     La Capital etiqueta Alcorta (https://www.lacapital.com.ar/alcorta-a1004991.html).
  2. Medios de la zona: Región 360, Venado 24, El Correo de Firmat, Sur24, Info Más Noticias, Pueblo Regional,
     Casilda Plus (https://casildaplus.com), La Voz de Casilda.
  3. Etiquetas por localidad de La Capital (más rápidas que la portada), por ejemplo
     https://www.lacapital.com.ar/maximo-paz-a54870.html, …/elortondo-a24215.html, …/chabas-a30212.html,
     …/casilda-a43519.html, …/villa-constitucion-a22780.html, …/arroyo-seco-a24122.html; para otras
     localidades, buscá «lacapital.com.ar <localidad>» y usá su página de etiqueta. Además La Capital
     La Región (https://www.lacapital.com.ar/secciones/laregion.html) y Policiales.
  4. Agregadores regionales: Vía País Rosario (https://viapais.com.ar/rosario/), Aire de Santa Fe
     (etiquetas por localidad), El Litoral Regionales, Rosario3 último momento, Conclusión, El Ciudadano.
  5. Nacionales, a la par de los grandes: Infobae (https://www.infobae.com/ultimas-noticias/), Clarín
     (https://www.clarin.com/ultimo-momento/), La Nación, TN, Ámbito (economía y dólar), Página/12, Perfil,
     Cadena 3, Boletín Oficial (https://www.boletinoficial.gob.ar/, primera sección del día) y WebSearch
     «último momento» / «hoy» Argentina. Para el dólar, una fuente de cotización del día.
  6. SMN alertas (https://www.smn.gob.ar/alertas) y WebSearch con «Alcorta» y con las localidades de la
     zona + «hoy» / «último momento».
  7. **Comunicados por mail:** buscá con Gmail (`newer_than:2h -category:promotions -category:social`)
     mails de comunas, municipios, bomberos, policía, clubes o radios de la zona dirigidos al portal
     (gacetillas). Son fuentes directas: publicalos con la misma rapidez, nombrando a quien lo comunicó.
  Facebook e Instagram (páginas de comunas, radios como Radio Líder Bigand 90, bomberos) **no se pueden leer
  desde acá**: no lo intentes ni uses la sesión del dueño. Lo que publiquen ahí entra solo si otro medio lo
  levanta o si llega por mail.
- **Misterios: el motor del portal (Analytics 25/11–22/12/2026).** De las 7 páginas más vistas, 5 son misterios:
  la curva de Pastorino (2.000 vistas), el objeto con estela (1.200), los gritos de «la Llorona» (552), la Ruta 90
  (291) y la «mujer» que dice… (151); el 90 % de los lectores llega por Facebook. Por eso: **al menos 3 misterios
  nuevos por día** entre guardias y tandas, con estas dos reglas del dueño (23/12/2026):
  1. **Solo casos actuales.** El avistamiento, la aparición, el video o el testimonio tienen que ser de ahora:
     de los **últimos meses** (como máximo 1–2 años). «Los misterios del año 1960 o más viejos no le importan a
     nadie». Nada de leyendas antiguas, crímenes históricos, batallas ni casos de los 70, 80 o 90 (Pavón, Totoras
     1886, fantasma de 1930, Uritorco 1986, Madariaga 1993, etc.). Un lugar con fama vieja sirve solo si hay un
     hecho **nuevo y fechado** (alguien lo vio o lo filmó este año), y la nota se cuenta desde ese hecho nuevo.
     **Excepción (dueño, 23/12/2026):** las **leyendas vivas de la zona sur cercana**, las que el boca a boca
     mantiene hoy y la gente sigue contando (como la curva de Pastorino, la nota más leída del mes), sí sirven,
     contadas desde lo que dicen hoy los vecinos.
  2. **Primero la zona sur cercana**, para no perder a los lectores locales (Analytics 23/12: Alcorta −85 % y
     Venado Tuerto −96 % mientras Santa Fe capital subía): Alcorta, Bigand, Máximo Paz, Peyrano, Santa Teresa,
     Carreras, Pavón Arriba, Juncal, Arteaga, Chabás, Firmat, Villa Constitución, Godeken, Cañada de Gómez,
     Casilda, Venado Tuerto, Elortondo, Melincué, Wheelwright, Hughes, Acebal. Después el resto de la provincia, y
     solo si no hay nada de eso, el país. Al menos 2 de los 3 del día tienen que ser de esta zona, cada uno con placa y Reel al
  instante, con títulos que empiecen con «Misterios de la zona:» o «Misterios argentinos:» y un gancho concreto
  (lugar + lo que vieron). Si al mediodía todavía no salió ninguno, la próxima guardia lo busca primero.
- **Notas que generan debate (pedido del dueño, 23/12/2026).** Las notas polémicas o revulsivas hacen que la
  gente comente y comparta, y eso es lo que más empuja el alcance en Facebook e Instagram. En cada vuelta buscá
  también temas de la zona que dividan opiniones y publicalos al instante, como cualquier primicia: aumentos de
  tasas, tarifas, colectivos o combustible; decisiones de comunas y municipios (obras, multas, ordenanzas,
  horarios, permisos); inseguridad, picadas, motos con escape libre, animales sueltos, basurales, calles rotas,
  obras demoradas; cortes de luz y agua; reclamos de vecinos; medidas del gobierno provincial o nacional que
  pegan en el bolsillo de la zona; fallos o castigos que la gente discute. Cómo hacerlo:
  - El título y el gancho van directo al conflicto (qué se decidió, a quién le pega, cuánto cuesta) y la placa o el
    posteo terminan con una pregunta a los lectores («¿Estás de acuerdo?», «¿Qué harías vos?», «¿En tu pueblo
    pasa lo mismo?»).
  - La polémica sale de los hechos, nunca inventada ni exagerada: todo lo que dice la nota tiene que estar en la
    fuente. Si hay dos partes, que aparezcan las dos (el reclamo y la respuesta de la comuna, del gobierno o del
    acusado); en temas políticos, tratá igual a todos los partidos y no opines.
  - Nunca: acusar a una persona con nombre sin una fuente que lo diga, burlarse de vecinos comunes, insultos, ni
    temas que ataquen a alguien por su origen, religión o condición. Se discute la medida o el hecho, no a una
    persona común.
- **Contenido valioso, con la misma prioridad que las primicias (pedido del dueño, 20/12/2026).** En cada
  vuelta buscá también contenido que la gente quiera leer y compartir, aunque no sea de última hora:
  - **Misterios y paranormales** de la zona y del país (sección 1 ter: casos actuales, apariciones, luces en el
    cielo, casas embrujadas, relatos de vecinos y de canales de YouTube o páginas de misterio, contados como
    relato, sin verificar si lo sobrenatural es cierto). Son lo que más lee el portal.
  - **Historias de vecinos y curiosidades** de Alcorta y la zona: personajes, emprendedores, récords,
    hallazgos, animales insólitos, fotos y videos virales grabados en la región.
  - **Información útil para el bolsillo y el día a día**: aumentos y cronogramas (ANSES, jubilaciones, AUH,
    aguinaldo), tarifas, dólar, beneficios y descuentos, trámites, feriados, cortes programados.
  Elegí lo mejor que encuentres (calidad antes que cantidad, pero sin quedarte quieto si hay algo bueno),
  publicalo al instante con su placa (y Reel en los misterios, sección 1 ter) y no repitas temas ya publicados.
- **Si no hay nada nuevo y caliente ni contenido valioso, no publiques nada** y terminá sin mensajes. No completes con notas flojas.
- **Si hay:** nota con `destacada: true` si es de Alcorta o muy fuerte, foto según la sección 3 (sin logos;
  si no hay foto del hecho, solo de archivo del mismo lugar, institución o persona, como dice la sección 3), y
  **placa en IG + FB + TikTok al instante (2–3 minutos, lo mínimo que acepta Metricool), como todas: sin tope propio y sin
  separación**, respetando el blindaje contra bloqueos de la sección 7.7 (TikTok máximo 12 en 24 h). Si la placa no se puede generar, la nota igual se publica.
- Mismo cuidado que siempre: sin nombres de víctimas no confirmados por la Policía, sin menores
  identificables, nombrando la fuente en el primer párrafo.
- **Choques con la tanda:** si el push es rechazado, `git pull --rebase` y volver a empujar (como en la sección 4).
  Si una tanda ya publicó el hecho, no lo repitas.
- **Registro:** una línea corta en `herramientas/registro.txt` solo cuando publiques algo:
  `AAAA-MM-DD HH:MM | guardia de primicias: <id> | redes: <hora> IG+FB+TikTok | fuente: ...`.
