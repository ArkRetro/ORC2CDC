#!/usr/bin/env python3
"""moto_sonido.py: (Rev 2.15.79) los sonidos de BlostKira Bike, SINTETIZADOS aqui (sin grabaciones de ninguna moto, pelicula ni juego), en el
formato 'DLS1' (mono 16 kHz, ADPCM) y con los filtros de tools/v8_sintetico.py:
 - KSFX.DAT, las 6 muestras de la mezcla por capas de la demo (demo/main.c vsf_paso): 0 arranque, 1 medio, 2 aceleracion, 3 retencion,
   4 ralenti y 5 alto. Un cuatro cilindros en linea de moto que sube mucho de vueltas (encendidos a 2 por vuelta, con la aspereza de las
   medias vueltas) y, detras, el zumbido de un motor electrico;
 - KTURB.DAT, el turbo: la carga que sube, el chispazo electrico y el chorro.
Los bucles cierran sin salto. Repetible (semilla fija).

Uso: python3 -I tools/moto_sonido.py <dir de salida> [--wav]"""
import argparse, os, sys, wave
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import v8_sintetico as v8
from movil_sonido import norma, sin_continua

HZ = v8.HZ; SEMILLA = 79
CIL = np.array([1.0, .90, 1.06, .95])                          # los cuatro escapes no suenan igual (la aspereza)


def cuatro(vueltas, carga, rng):
    """el escape con la fase del ciguenal en vueltas (muestra a muestra): un pulso por encendido, el aire de la admision y los dos tubos
    (resonancias fijas a 430, 1150 y 2600 Hz)"""
    e = vueltas * 2; i = np.floor(e).astype(int); u = e - i; g = CIL[i % 4]
    x = g * np.exp(-u * 5.5) * (1 - np.exp(-u * 40)) + 0.35 * g * np.sin(2 * np.pi * e) + 0.16 * carga * np.sin(4 * np.pi * e + .7)
    x = x - x.mean() + (0.02 + 0.07 * carga) * rng.standard_normal(len(x)) * np.exp(-u * 3)
    y = 0.55 * norma(x)
    for f, q, k in ((430, 2.2, .7), (1150, 2.5, .55), (2600, 2.0, .35 + .25 * carga)): _, b = v8.pasabajos(x, np.full(len(x), float(f)), q); y = y + k * norma(b)
    y, _ = v8.pasabajos(np.tanh((0.7 + 0.7 * carga) * norma(y)), np.full(len(x), 2600.0 + 2400.0 * carga), 1.1)   # (sin lo mas aspero)
    return norma(sin_continua(y))


def electrico(f):
    """el zumbido del motor electrico a f Hz (muestra a muestra)"""
    a = 2 * np.pi * np.cumsum(f) / HZ; return norma(np.sin(a) + 0.45 * np.sin(2.0 * a + .4) + 0.35 * np.sin(1.5 * a) + 0.2 * np.sin(3.0 * a + 1))


def bucle(rpm, carga, k_el, rng, dur=1.0):
    """un bucle que cierra: un numero entero de ciclos de 2 vueltas (los 4 encendidos) y el final fundido con lo de antes del principio"""
    nc = max(1, int(round(rpm / 120.0 * dur))); n = int(round(nc * 120.0 / rpm * HZ)); x = int(0.06 * HZ); t = np.arange(n + x)
    y = cuatro(t * (2.0 * nc / n), carga, rng) + k_el * electrico(np.full(n + x, HZ * round(rpm / 60 * 7 * n / HZ) / n))
    r = np.linspace(0, 1, x); y[:x] = y[:x] * r + y[n:] * (1 - r); return y[:n]


def rampa(r0, r1, dur, forma, carga, k_el, rng):
    n = int(dur * HZ); t = np.arange(n) / HZ; r = r0 + (r1 - r0) * forma(t / dur)
    return cuatro(np.cumsum(r / 60.0 / HZ), carga, rng) + k_el * electrico(r / 60 * 7), t


def aceleracion(dur=2.5):
    y, t = rampa(3600, 13200, dur, lambda u: (1 - np.exp(-1.9 * u)) / (1 - np.exp(-1.9)), 1.0, .32, np.random.default_rng(SEMILLA + 1))
    return y * np.clip(t / .04, 0, 1) * np.clip((dur - t) / .5, 0, 1) ** 1.2 * (.75 + .25 * t / dur)


def turbo(dur=2.4):
    """la carga (un silbido de 300 a 3400 Hz), el chispazo (rafagas de ruido) y el chorro, que se apaga desde 1,6 s"""
    rng = np.random.default_rng(SEMILLA + 2); n = int(dur * HZ); t = np.arange(n) / HZ; k = 1 - np.exp(-t * 3.2)
    golpe = np.exp(-t * 11) * np.sin(2 * np.pi * (58 * t + 7 * (1 - np.exp(-t * 20)))); ch, _ = v8.pasabajos(rng.standard_normal(n), 500 + 2600 * k, .9)
    puerta = np.repeat(rng.random(n // 160 + 1) > .55, 160)[:n] * np.exp(-t * 2.2); chispa = np.sign(np.sin(2 * np.pi * 118 * t)) * rng.standard_normal(n) * puerta
    y = 1.3 * golpe + .60 * norma(ch) * np.clip(t / .03, 0, 1) + .75 * electrico(300 + 3100 * k) * (.4 + .6 * k) + .5 * chispa
    return sin_continua(np.tanh(y)) * np.clip((dur - t) / .8, 0, 1) ** 1.2


def muestras():
    rng = np.random.default_rng(SEMILLA); arr, t = rampa(300, 1500, 2.0, lambda u: np.where(u < .2, u * .8, np.exp(-((u - .42) / .14) ** 2) * 4.2 + .9 * np.clip((u - .2) * 3, 0, 1)), .7, .25, rng)
    ret, _ = rampa(9500, 2600, 2.2, lambda u: 1 - np.exp(-2.6 * u), .1, .45, rng)
    M = [arr, bucle(5200, .75, .28, rng), aceleracion(), ret, bucle(1500, .3, .16, rng, 1.2), bucle(10400, 1.0, .34, rng)]
    for k in (0, 3): f = int(.02 * HZ); r = np.linspace(0, 1, f); M[k][:f] *= r; M[k][-f:] *= r[::-1]
    return M


def fuerte(x, db):
    """(Rev 2.15.80) a db de media (RMS), con los picos redondeados y no cortados: el motor en carrera, por encima de la retencion"""
    x = norma(x); lo, hi = .01, 4.0
    for _ in range(40):
        g = (lo + hi) / 2; y = .89 * np.tanh(g * x); lo, hi = (g, hi) if y.std() < 10 ** (db / 20) else (lo, g)
    return np.round(y * 32767).astype(np.int16)


FUERTE = {1: -8.5, 5: -8.0, 4: -12.5}                          # los bucles: medio, alto y ralenti


def main():
    ap = argparse.ArgumentParser(description='los sonidos de BlostKira Bike (KSFX.DAT, KTURB.DAT)'); ap.add_argument('salida'); ap.add_argument('--wav', action='store_true')
    a = ap.parse_args(); import delorean_sonido as ds
    alto = lambda x: np.round(x / np.abs(x).max() * 10 ** (-2 / 20) * 32767).astype(np.int16)
    M = muestras(); P = [v8.pcm(x) for x in M]; P[2] = alto(M[2]); P = [fuerte(M[k], FUERTE[k]) if k in FUERTE else p for k, p in enumerate(P)]; T = [alto(turbo())]; os.makedirs(a.salida, exist_ok=True)
    for nom, L in (('KSFX.DAT', P), ('KTURB.DAT', T)):
        b = ds.empaqueta(L)
        with open(os.path.join(a.salida, nom), 'wb') as f: f.write(b)
        print('%s: %d bytes; %s' % (nom, len(b), ', '.join('%.2f s' % (len(p) / HZ) for p in L)))
    if a.wav:
        for k, (n, p) in enumerate(zip(('arranque', 'medio', 'aceleracion', 'retencion', 'ralenti', 'alto', 'turbo'), P + T)):
            with wave.open(os.path.join(a.salida, 'moto_%d_%s.wav' % (k, n)), 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(HZ); w.writeframes(p.tobytes())


if __name__ == '__main__':
    main()
