#!/usr/bin/env python3
"""movil_sonido.py: (Rev 2.15.69) los sonidos de Blost-movil, SINTETIZADOS aqui (sin grabaciones de ningun coche, pelicula ni juego), en el
formato 'DLS1' (mono 16 kHz, ADPCM) de tools/v8_sintetico.py, de donde salen el V8 y los filtros:
 - MSFX.DAT, las 6 muestras de la mezcla por capas de la demo (demo/main.c vsf_paso): 0 arranque, 1 medio, 2 el RUGIDO de la aceleracion,
   3 retencion, 4 ralenti y 5 alto. Un V8 grave con una turbina detras: silbido de alabes (varios parciales) y aire;
 - MTURB.DAT, el turbo: el encendido de la tobera, el chorro (ruido grave con llamaradas) y la turbina que sube.
Los bucles cierran sin salto. Repetible (semilla fija).

Uso: python3 -I tools/movil_sonido.py <dir de salida> [--wav]"""
import argparse, os, sys, wave
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import v8_sintetico as v8

HZ = v8.HZ; SEMILLA = 89


def norma(x): return x / (np.sqrt((x ** 2).mean()) + 1e-9)


def sin_continua(x, fc=32.0):
    """fuera la componente continua y lo que no se oye (los pulsos del V8 son todos hacia arriba): paso alto de dos polos"""
    a = np.exp(-2 * np.pi * fc / HZ)
    for _ in range(2):
        lo = np.empty(len(x)); s = x[0]
        for i, v in enumerate(x): s = (1 - a) * v + a * s; lo[i] = s
        x = x - lo
    return x


def v8m(*a): return norma(sin_continua(v8.motor(*a)))


def turbina(f, rng, aire=0.5):
    """el silbido de los alabes a f Hz (muestra a muestra) y el aire que lo sigue"""
    fa = 2 * np.pi * np.cumsum(f) / HZ
    s = np.sin(fa) + 0.5 * np.sin(1.503 * fa + 1) + 0.3 * np.sin(0.5 * fa) + 0.22 * np.sin(2.01 * fa + 2)
    _, a = v8.pasabajos(rng.standard_normal(len(f)), 0.8 * f + 200, 1.2)
    return norma(s) * (1 - aire) + norma(a) * aire


def chorro(n, rng, corte=520.0):
    """el fuego de la tobera: ruido grave saturado con llamaradas irregulares"""
    x, _ = v8.pasabajos(rng.standard_normal(n), np.full(n, corte), 0.9); _, y = v8.pasabajos(rng.standard_normal(n), np.full(n, 1500.0), 1.0)
    k = rng.random(n // 640 + 3) ** 2; am = np.interp(np.arange(n) / 640.0, np.arange(len(k)), k)
    return np.tanh(1.5 * norma(x) * (0.55 + 0.9 * am)) + 0.25 * norma(y) * (0.4 + am)


def bucle(rpm, f, rng, carga, k_tur, k_cho):
    """unos 3,5 s en bucle: numero entero de ciclos del motor y de la turbina, y el final fundido con el principio"""
    c = 60.0 / rpm; nd = int(round(round(3.5 / c) * c * HZ)); fu = int(0.3 * HZ); n = nd + fu
    f = round(f * nd / HZ / 2) * 2 * HZ / nd                          # (el parcial a la mitad tambien cierra)
    y = v8m(rpm, n / HZ + 0.01, rng, carga)[:n] + k_tur * turbina(np.full(n, f), rng, 0.45) + k_cho * norma(chorro(n, rng))
    y = sin_continua(np.tanh(0.75 * y)); x = y[:nd].copy(); r = np.linspace(0, 1, fu); q = np.sqrt(r); x[:fu] = x[:fu] * q + y[nd:] * np.sqrt(1 - r)
    return x


def rugido(dur=2.6):
    """la aceleracion: el V8 de 1500 a 6200 rpm con su octava grave, el chorro que se abre y la turbina de 260 a 1900 Hz"""
    rng = np.random.default_rng(SEMILLA + 1); n = int(dur * HZ); t = np.arange(n) / HZ; k = (1 - np.exp(-t * 1.5)) / (1 - np.exp(-dur * 1.5))
    m = v8m(1500, dur + 0.01, rng, 1.0, 6200)[:n]; g = v8m(750, dur + 0.01, rng, 1.0, 3100)[:n]
    f = 260 + 1640 * k; cho, _ = v8.pasabajos(rng.standard_normal(n), 220 + 1300 * k, 1.1)
    grave = np.sin(2 * np.pi * np.cumsum(38 + 34 * k) / HZ)
    y = m + 0.8 * g + 0.75 * norma(cho) * (0.5 + 0.5 * k) + 0.30 * turbina(f, rng, 0.4) * k + 0.7 * grave
    y = sin_continua(np.tanh(0.95 * y)); e = np.clip(t / 0.05, 0, 1) * np.clip((dur - t) / 0.55, 0, 1) ** 1.2
    return y * (0.72 + 0.28 * k) * e


def turbo(dur=2.4):
    """el turbo: golpe del encendido, el chorro a fondo y la turbina de 400 a 3200 Hz; se apaga desde 1,6 s"""
    rng = np.random.default_rng(SEMILLA + 2); n = int(dur * HZ); t = np.arange(n) / HZ; k = 1 - np.exp(-t * 2.6)
    golpe = np.exp(-t * 9) * np.sin(2 * np.pi * (46 * t + 6 * (1 - np.exp(-t * 18)))); ch, _ = v8.pasabajos(rng.standard_normal(n), 300 + 1900 * np.exp(-t * 3) + 500 * k, 0.9)
    y = 1.5 * golpe + 0.75 * norma(ch) * np.clip(t / 0.02, 0, 1) * (0.75 + 0.4 * np.exp(-t * 5)) + 0.55 * norma(chorro(n, rng, 380.0)) * k + 0.38 * turbina(400 + 2800 * k, rng, 0.35) * k
    return np.tanh(1.1 * y) * np.clip((dur - t) / 0.8, 0, 1) ** 1.2


def muestras():
    rng = np.random.default_rng(SEMILLA); cat = np.concatenate; n = int(2.2 * HZ); t = np.arange(n) / HZ
    arr = cat([v8.motor(0.1, 0.25, rng, 0.2, 900) * np.linspace(0, 1, int(0.25 * HZ)), v8.motor(900, 0.6, rng, 0.9, 2600), v8.motor(2600, 1.35, rng, 0.4, 750)])[:n]
    arr = np.tanh(0.8 * (norma(sin_continua(arr)) + 0.45 * turbina(180 + 520 * np.clip(t / 1.1, 0, 1) ** 2 * np.exp(-np.clip(t - 1.1, 0, 9) * 0.6), rng, 0.5) * np.clip(t / 0.8, 0, 1)))
    m = int(2.3 * HZ); u = np.arange(m) / HZ
    ret = np.tanh(0.8 * (v8m(4200, 2.31, rng, 0.0, 1200)[:m] + 0.5 * turbina(1500 - 1100 * (1 - np.exp(-u * 1.6)), rng, 0.5)))
    M = [arr, bucle(2100, 620, rng, 0.8, .30, .45), rugido(), ret, bucle(700, 210, rng, 0.35, .28, .22), bucle(4200, 1180, rng, 1.0, .34, .60)]
    for k in (0, 3): f = int(0.02 * HZ); r = np.linspace(0, 1, f); M[k][:f] *= r; M[k][-f:] *= r[::-1]
    return M


def main():
    ap = argparse.ArgumentParser(description='los sonidos de Blost-movil (MSFX.DAT, MTURB.DAT)'); ap.add_argument('salida'); ap.add_argument('--wav', action='store_true')
    a = ap.parse_args(); import delorean_sonido as ds
    os.makedirs(a.salida, exist_ok=True); P = [v8.pcm(x) for x in muestras()]; z = turbo(); T = [np.round(z / np.abs(z).max() * 10 ** (-2 / 20) * 32767).astype(np.int16)]
    # (el rugido y el turbo, por pico: son los que tienen que imponerse)
    r = rugido(); P[2] = np.round(r / np.abs(r).max() * 10 ** (-2 / 20) * 32767).astype(np.int16)
    for nom, L in (('MSFX.DAT', P), ('MTURB.DAT', T)):
        b = ds.empaqueta(L)
        with open(os.path.join(a.salida, nom), 'wb') as f: f.write(b)
        print('%s: %d bytes; %s' % (nom, len(b), ', '.join('%.2f s' % (len(p) / HZ) for p in L)))
    if a.wav:
        for k, (n, p) in enumerate(zip(('arranque', 'medio', 'rugido', 'retencion', 'ralenti', 'alto', 'turbo'), P + T)):
            with wave.open(os.path.join(a.salida, 'movil_%d_%s.wav' % (k, n)), 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(HZ); w.writeframes(p.tobytes())


if __name__ == '__main__':
    main()
