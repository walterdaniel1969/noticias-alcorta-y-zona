#!/usr/bin/env python3
"""Música de fondo original (sin copyright) para los Reels de Noticias Alcorta y Zona.

Se sintetiza por completo con numpy: no usa samples ni temas de terceros, así que es
100% propia y libre de derechos. Estilo "news / corporate pop" moderno, 112 BPM en La menor:
  - Intro de 2 compases (pad + arpegio filtrado), después entra la batería completa.
  - Bombo en negras con "pumping" (el pad y el bajo respiran con cada golpe), palmas en 2 y 4,
    hi-hats en corcheas con swing y hi-hat abierto a contratiempo.
  - Bajo sincopado, pad de acordes (Am9 – Fmaj7 – Cadd9 – G6) y arpegio pluck con eco.
  - Al final, golpe de cierre con platillo y el pad que se apaga, alineado con el cierre del Reel.

Uso: python3 musica.py SALIDA.wav DURACION [--final SEGUNDO_DEL_GOLPE] [--variante N]
"""
import math
import sys
import wave

import numpy as np

SR = 48000
BPM = 112
BEAT = 60 / BPM
BAR = 4 * BEAT

# (raíz del bajo, notas del pad) en semitonos MIDI
PROGRESIONES = [
    [(45, [57, 60, 64, 67, 71]), (41, [53, 57, 60, 64, 69]), (48, [55, 60, 64, 67, 74]), (43, [55, 59, 62, 64, 67])],
    [(45, [57, 60, 64, 67, 71]), (48, [55, 60, 64, 67, 74]), (43, [55, 59, 62, 66, 69]), (41, [53, 57, 60, 64, 69])],
    [(41, [53, 57, 60, 64, 69]), (43, [55, 59, 62, 64, 67]), (45, [57, 60, 64, 67, 71]), (45, [57, 60, 64, 67, 72])],
]


def hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def env(n, a, d, s=1.0, r=None):
    """Envolvente ataque-caída exponencial (o ASR si se da r)."""
    t = np.arange(n) / SR
    e = np.minimum(1.0, t / max(a, 1e-4))
    if r is None:
        return e * np.exp(-np.maximum(0, t - a) / d)
    sal = np.clip((n / SR - t) / r, 0, 1)
    return e * s * sal


def poner(buf, x, t):
    i = int(t * SR)
    if i >= len(buf) or i + len(x) <= 0:
        return
    j = min(len(buf), i + len(x))
    if i < 0:
        x, i = x[-i:], 0
    buf[i:j] += x[: j - i]


def pasabajos(x, corte):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    X *= 1 / np.sqrt(1 + (f / corte) ** 4)
    return np.fft.irfft(X, len(x))


def pasaaltos(x, corte):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    X *= 1 / np.sqrt(1 + (corte / np.maximum(f, 1)) ** 4)
    return np.fft.irfft(X, len(x))


# ------------------------------------------------------------------ instrumentos
def bombo():
    n = int(SR * 0.42)
    t = np.arange(n) / SR
    f = 46 + 115 * np.exp(-t * 32)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 7.5)
    x += 0.35 * np.sin(2 * np.pi * np.cumsum(f * 2) / SR) * np.exp(-t * 40)
    return np.tanh(x * 1.6) * 0.9


def palmas(rng):
    n = int(SR * 0.3)
    t = np.arange(n) / SR
    ruido = pasaaltos(rng.standard_normal(n), 900)
    ruido = pasabajos(ruido, 6000)
    e = np.zeros(n)
    for k, retardo in enumerate((0, 0.009, 0.018)):
        i = int(retardo * SR)
        e[i:] += np.exp(-(t[: n - i]) * (90 if k < 2 else 22))
    x = ruido * e
    return x / (np.abs(x).max() + 1e-9) * 0.5


def hihat(rng, largo=0.045):
    n = int(SR * (largo + 0.05))
    x = pasaaltos(rng.standard_normal(n), 7000)
    x *= env(n, 0.001, largo / 3)
    return x / (np.abs(x).max() + 1e-9) * 0.22


def platillo(rng):
    n = int(SR * 2.6)
    x = pasaaltos(rng.standard_normal(n), 3500)
    x *= env(n, 0.002, 0.8)
    return x / (np.abs(x).max() + 1e-9) * 0.35


def saw(f, n, armonicos=9, brillo=5.0):
    t = np.arange(n) / SR
    x = np.zeros(n)
    for k in range(1, armonicos + 1):
        if f * k > 9000:
            break
        x += np.sin(2 * np.pi * f * k * t + k) / k * math.exp(-k / brillo)
    return x


def pad(notas, dur, brillo=4.5):
    n = int(dur * SR)
    x = np.zeros(n)
    for m in notas:
        f = hz(m)
        for det in (-0.11, 0.0, 0.12):
            x += saw(f * 2 ** (det / 12), n, 8, brillo)
    x *= env(n, 0.25, 0, 1.0, 0.35)
    return x / max(1, len(notas)) * 0.16


def pluck(m, dur=0.32):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = hz(m)
    x = (np.sin(2 * np.pi * f * t) + 0.45 * np.sin(4 * np.pi * f * t) * np.exp(-t * 18)
         + 0.2 * np.sin(6 * np.pi * f * t) * np.exp(-t * 30))
    return x * env(n, 0.003, 0.11) * 0.16


def bajo(m, dur):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = hz(m)
    x = np.sin(2 * np.pi * f * t) + 0.3 * np.sin(4 * np.pi * f * t) + 0.12 * saw(f, n, 5, 3)
    x = np.tanh(x * 1.3) * env(n, 0.004, 0, 1.0, 0.05)
    return x * 0.42


# ----------------------------------------------------------------------- tema
def componer(duracion, final=None, variante=0):
    """Devuelve audio estéreo (n, 2) de 'duracion' segundos. 'final' = segundo del golpe de cierre."""
    rng = np.random.default_rng(42 + variante)
    prog = PROGRESIONES[variante % len(PROGRESIONES)]
    n = int(duracion * SR) + SR
    batería = np.zeros(n)
    armonia = np.zeros(n)
    bajos = np.zeros(n)
    arpegio = np.zeros(n)
    final = duracion - 2.4 if final is None else final
    k_bombo, k_palma = bombo(), palmas(rng)
    hats = [hihat(rng) for _ in range(4)]
    hat_abierto = hihat(rng, 0.22)
    compases = int(math.ceil(final / BAR)) + 1
    for c in range(compases):
        t0 = c * BAR
        if t0 >= final:
            break
        raiz, notas = prog[c % 4]
        intro = c < 2
        # pad
        poner(armonia, pad(notas, BAR + 0.3, 3.0 if intro else 4.5), t0)
        # arpegio en semicorcheas
        orden = [0, 2, 4, 1, 3, 2, 4, 3]
        for s in range(16):
            ts = t0 + s * BEAT / 4
            if ts >= final:
                break
            m = notas[orden[s % 8] % len(notas)] + 12
            vel = 1.0 if s % 4 == 0 else 0.7
            poner(arpegio, pluck(m) * vel * (0.6 if intro else 1.0), ts)
        if intro:
            continue
        # batería
        for b in range(4):
            tb = t0 + b * BEAT
            if tb >= final:
                break
            poner(batería, k_bombo, tb)
            if b in (1, 3):
                poner(batería, k_palma, tb)
            for h in range(2):
                sw = 0.035 * BEAT if h == 1 else 0
                poner(batería, hats[(b * 2 + h) % 4] * (1.0 if h else 0.7), tb + h * BEAT / 2 + sw)
            if b % 2 == 1:
                poner(batería, hat_abierto * 0.6, tb + BEAT / 2)
        # relleno cada 4 compases
        if c % 4 == 3:
            for s in range(4):
                poner(batería, k_palma * (0.4 + 0.15 * s), t0 + 3 * BEAT + s * BEAT / 4)
        # bajo sincopado
        patron = [(0, 0.45, 0), (0.75, 0.2, 0), (1.5, 0.45, 12), (2.0, 0.45, 0), (2.75, 0.2, 0), (3.5, 0.4, 7)]
        for pos, largo, salto in patron:
            tb = t0 + pos * BEAT
            if tb < final:
                poner(bajos, bajo(raiz + salto - 12 + 12, largo * BEAT * 1.6), tb)
    # "pumping": el pad y el bajo respiran con el bombo
    t = np.arange(n) / SR
    fase = np.mod(t, BEAT)
    bombea = 1 - 0.55 * np.exp(-fase / 0.11)
    bombea[t < 2 * BAR] = 1.0
    armonia *= bombea
    bajos *= bombea
    # eco del arpegio (corchea con puntillo), un poco a cada lado
    eco_t = int(BEAT * 0.75 * SR)
    eco_l = np.zeros(n)
    eco_r = np.zeros(n)
    eco_l[eco_t:] = arpegio[:-eco_t] * 0.45
    eco_r[2 * eco_t:] = arpegio[: -2 * eco_t] * 0.3
    # intro filtrada que se abre
    intro_n = int(2 * BAR * SR)
    if intro_n < n:
        armonia[:intro_n] = pasabajos(armonia[:intro_n], 1400)
    # golpe de cierre
    cierre = np.zeros(n)
    poner(cierre, bombo() * 1.1, final)
    poner(cierre, platillo(rng), final)
    raiz, notas = prog[0]
    poner(cierre, pad(notas + [notas[0] + 12], max(0.5, duracion - final + 0.5), 5) * 1.6 * env(int(max(0.5, duracion - final + 0.5) * SR), 0.01, 1.1), final)
    poner(cierre, bajo(raiz - 12 + 12, 1.2) * env(int(1.2 * SR), 0.005, 0.5), final)
    # subida (riser) antes del golpe
    largo_r = min(2 * BAR, final)
    nr = int(largo_r * SR)
    r = pasaaltos(rng.standard_normal(nr), 2500) * np.linspace(0, 1, nr) ** 2.2 * 0.18
    poner(cierre, r, final - largo_r)
    mono = batería * 0.5 + bajos * 0.55 + cierre * 0.8
    L = mono + armonia * 1.55 + arpegio * 1.35 + eco_l * 1.3
    R = mono + armonia * 1.65 + arpegio * 1.2 + eco_r * 1.3
    x = np.stack([L, R], 1)[: int(duracion * SR)]
    # fundido final y limitador suave
    f = int(0.6 * SR)
    x[-f:] *= np.linspace(1, 0, f)[:, None]
    x[: int(0.02 * SR)] *= np.linspace(0, 1, int(0.02 * SR))[:, None]
    x = x / (np.abs(x).max() + 1e-9)
    x = np.tanh(x * 1.1) / np.tanh(1.1)
    return (x / (np.abs(x).max() + 1e-9) * 0.89).astype(np.float32)


def escribir(ruta, x):
    with wave.open(ruta, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    dur = float(sys.argv[2])
    fin = float(sys.argv[sys.argv.index("--final") + 1]) if "--final" in sys.argv else None
    var = int(sys.argv[sys.argv.index("--variante") + 1]) if "--variante" in sys.argv else 0
    escribir(sys.argv[1], componer(dur, fin, var))
    print("OK", sys.argv[1])
