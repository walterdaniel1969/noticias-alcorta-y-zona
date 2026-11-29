#!/usr/bin/env python3
"""Genera el audio "Escuchar noticia" de las notas que todavía no lo tienen.

Voz: Piper (síntesis de voz libre y de código abierto, corre sin servicios externos),
modelo es_AR "daniela" (español rioplatense). Si en el futuro se carga la clave de MiniMax
como secreto MINIMAX_API_KEY, se puede cambiar por la voz Friendly_Person del portal.

Para cada nota de la portada (NOTICIAS en index.html) sin audio/notas/<id>.mp3:
  1. Arma el texto: titular, bajada y cuerpo (sin hashtags ni la línea "link en bio"),
     con montos y abreviaturas escritos como se dicen ("$570.000" -> "570.000 pesos").
  2. Lo sintetiza con Piper y lo guarda en MP3 (mono, 64 kbps) en audio/notas/<id>.mp3.
  3. Agrega el reproductor "🔊 Escuchar noticia" a la página notas/<id>.html si no lo tenía.

Lo corre GitHub Actions (.github/workflows/audios.yml). Uso manual:
  python3 herramientas/audios_notas.py --modelo es_AR-daniela-high.onnx [--max 6]
"""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import wave

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDEX = os.path.join(RAIZ, "index.html")
AUDIOS = os.path.join(RAIZ, "audio", "notas")
NOTAS = os.path.join(RAIZ, "notas")


def notas_portada():
    with open(INDEX, encoding="utf-8") as f:
        txt = f.read()
    m = re.search(r"const NOTICIAS = (\[[\s\S]*?\n    \]);", txt)
    js = m.group(1)
    # convertir el literal JS (claves sin comillas, comas finales) a JSON
    js = re.sub(r"^(\s*)([A-Za-z0-9_]+):", r'\1"\2":', js, flags=re.M)
    js = re.sub(r",(\s*[\]}])", r"\1", js)
    return json.loads(js)


def texto_para_leer(n):
    partes = [n["titular"], n["bajada"]] + [
        p for p in n.get("cuerpo", [])
        if not p.strip().startswith("#") and "link en bio" not in p
    ]
    t = " ".join(p.strip() if re.search(r"[.!?:…]$", p.strip()) else p.strip() + "."
                 for p in partes if p and p.strip())
    t = re.sub(r"[\U0001F000-\U0001FAFF☀-➿️]", "", t)  # emojis
    t = t.replace("«", "").replace("»", "").replace("“", "").replace("”", "").replace('"', "")
    t = re.sub(r"US\$\s*([\d.,]+)", r"\1 dólares", t)
    t = re.sub(r"\$\s*([\d.,]+)", r"\1 pesos", t)
    t = re.sub(r"(\d)\s*%", r"\1 por ciento", t)
    t = re.sub(r"\bN[°º]\s*", "número ", t)
    t = re.sub(r"(\d)\s*km\b", r"\1 kilómetros", t)
    t = re.sub(r"(\d)\s*m²", r"\1 metros cuadrados", t)
    t = re.sub(r"\s+—\s+", ". ", t)
    t = re.sub(r"\s+", " ", t)
    return t.strip()


def sintetizar(voz, texto, ruta_wav):
    with wave.open(ruta_wav, "wb") as wf:
        if hasattr(voz, "synthesize_wav"):          # piper-tts >= 1.3
            voz.synthesize_wav(texto, wf)
        else:                                        # piper-tts 1.2
            voz.synthesize(texto, wf, sentence_silence=0.35)


def a_mp3(wav, mp3):
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", wav, "-af",
                    "highpass=f=70,loudnorm=I=-16:TP=-1.5:LRA=9,apad=pad_dur=0.4",
                    "-ac", "1", "-ar", "44100", "-b:a", "64k", mp3], check=True)


def agregar_reproductor(nid):
    ruta = os.path.join(NOTAS, nid + ".html")
    if not os.path.exists(ruta):
        return False
    with open(ruta, encoding="utf-8") as f:
        t = f.read()
    if 'class="audio-nota"' in t:
        return False
    bloque = ('        <div class="audio-nota"><span class="etiqueta">🔊 Escuchar noticia</span>'
              f'<audio controls preload="metadata" src="/audio/notas/{nid}.mp3"></audio></div>\n')
    m = re.search(r'(<p class="bajada">.*?</p>\n)', t)
    if not m:
        return False
    t = t[:m.end()] + bloque + t[m.end():]
    with open(ruta, "w", encoding="utf-8") as f:
        f.write(t)
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--modelo", required=True, help="ruta al .onnx de Piper (con su .onnx.json al lado)")
    ap.add_argument("--max", type=int, default=12, help="máximo de audios por corrida")
    a = ap.parse_args()
    pendientes = [n for n in notas_portada() if not os.path.exists(os.path.join(AUDIOS, n["id"] + ".mp3"))]
    print(f"Notas sin audio: {len(pendientes)}")
    if not pendientes:
        return
    from piper import PiperVoice
    voz = PiperVoice.load(a.modelo)
    os.makedirs(AUDIOS, exist_ok=True)
    hechos = 0
    for n in pendientes[: a.max]:
        try:
            with tempfile.TemporaryDirectory() as tmp:
                wav = os.path.join(tmp, "voz.wav")
                sintetizar(voz, texto_para_leer(n), wav)
                a_mp3(wav, os.path.join(AUDIOS, n["id"] + ".mp3"))
            pag = agregar_reproductor(n["id"])
            hechos += 1
            print("OK", n["id"], "(+ reproductor en su página)" if pag else "")
        except Exception as e:
            print("ERROR", n["id"], e, file=sys.stderr)
    print(f"Listo: {hechos} audios nuevos.")


if __name__ == "__main__":
    main()
