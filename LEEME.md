# Vigía de fuentes (rama `vigia`)

GitHub Actions («Vigía de fuentes», en `main`) corre `vigia.py` cada 5 minutos, gratis y sin Claude.
Revisa las fuentes de `fuentes.json` y anota en `pendientes.json` lo nuevo de las últimas 6 horas que menciona
Alcorta o la zona (`zona.json`) o que es un misterio. La guardia de primicias lo lee primero:

https://raw.githubusercontent.com/walterdaniel1969/noticias-alcorta-y-zona/vigia/pendientes.json

`estado.json` dice cuándo fue la última revisión y qué fuentes dieron error.
