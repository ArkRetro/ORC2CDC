#!/usr/bin/env python3
"""v8_sintetico.py: (Rev 2.15.62) un motor V8 SINTETIZADO aqui (sin grabaciones de ningun coche ni juego) para BLOSTE-A: BSFX.DAT en
el formato 'DLS1' de VSFX.DAT (tools/delorean_sonido.py: mono 16 kHz, ADPCM de Yamaha) con las 6 muestras que usa la mezcla por capas
de la demo (demo/main.c vsf_paso, VSF_CAPAS): 0 arranque, 1 capa media (bucle), 2 aceleracion, 3 frenada / retencion, 4 ralenti
(bucle) y 5 capa alta (bucle).

El sonido: un V8 de cigueñal cruzado da cuatro explosiones por vuelta a intervalos desiguales (el "borboteo"): un tren de pulsos a
4 x rpm / 60 Hz con su desfase par / impar, cada pulso un golpe amortiguado (resonancia del escape a ESCAPE_HZ y su doble), mas
un ruido de admision filtrado; todo por un pasa-bajos suave y un limitador (tanh). Los bucles duran BUCLE s con un numero entero de
ciclos de motor (sin salto al empalmar) y un fundido de cola con el principio. Repetible (semilla fija).

Uso: python3 -I tools/v8_sintetico.py <dir de salida> [--wav]"""
import argparse, os, sys, wave
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

HZ = 16000
BUCLE = 3.5
ESCAPE_HZ = 95.0
CAPAS_RPM = {'ralenti': 800, 'medio': 2400, 'alto': 4600}
SEMILLA = 8


def motor(rpm, dur, rng, carga=0.7, rpm1=None):
    """dur s de motor de rpm (o de rpm a rpm1 en rampa); carga: 0 retencion .. 1 a fondo"""
    n = int(dur * HZ); r = np.full(n, float(rpm)) if rpm1 is None else np.linspace(rpm, rpm1, n)
    fase = np.cumsum(r / 60.0 / HZ)                                # vueltas del cigueñal
    y = np.zeros(n)
    # los cuatro cilindros que explotan por vuelta, a 0, 0,22, 0,5 y 0,78 de vuelta (desigual: el borboteo del cruzado)
    for k, des in enumerate((0.0, 0.22, 0.5, 0.78)):
        f = (fase - des) % 1.0; nuevo = np.nonzero(np.diff(np.floor(fase - des)) > 0)[0] + 1
        amp = (0.75 + 0.25 * rng.random(len(nuevo))) * (1.0 if k % 2 == 0 else 0.82)
        for i, a in zip(nuevo, amp):
            L = min(n - i, int(0.03 * HZ)); t = np.arange(L) / HZ
            g = np.exp(-t * (55 + 0.02 * r[i])) * (np.sin(2 * np.pi * ESCAPE_HZ * t) + 0.45 * np.sin(2 * np.pi * 2.1 * ESCAPE_HZ * t + 0.6))
            y[i:i + L] += a * g
    ruido = rng.standard_normal(n); ruido = np.convolve(ruido, np.ones(9) / 9, 'same') * (0.05 + 0.18 * carga) * (r / 4000.0)
    y = y * (0.6 + 0.4 * carga) + ruido
    a = np.exp(-2 * np.pi * 2600.0 / HZ); z = np.zeros(n); s = 0.0
    for i in range(n): s = (1 - a) * y[i] + a * s; z[i] = s
    return np.tanh(1.6 * z / (np.abs(z).max() + 1e-9))


def bucle(rpm, rng, carga):
    ciclo = 60.0 / rpm; dur = round(BUCLE / ciclo) * ciclo; f = int(0.3 * HZ); nd = int(round(dur * HZ))
    y = motor(rpm, dur + 2 * f / HZ, rng, carga); x = y[:nd].copy(); r = np.linspace(0, 1, f)
    x[:f] = x[:f] * r + y[nd:nd + f] * (1 - r)                       # (el principio llega desde lo que sigue al final)
    return x


RMS_DB = -14.5                           # (al nivel de las capas de la vaina, tools/vaina_niveles.py: la mezcla de la demo es la misma)


def pcm(y, pico=10 ** (-3 / 20)):
    g = min(pico / (np.abs(y).max() + 1e-9), 10 ** (RMS_DB / 20) / (np.sqrt((y ** 2).mean()) + 1e-9))
    return np.clip(np.round(y * g * 32767), -32768, 32767).astype(np.int16)


def ariete(rng):
    """BARIE.DAT (demo/main.c MODO ARIETE): 0 la entrada (dos golpes graves, un barrido que sube y un acorde de bocina, 1,5 s) y
    1 el golpe a un coche (estallido grave con ruido, 0,55 s)"""
    t = np.arange(int(1.5 * HZ)) / HZ; y = np.zeros(len(t))
    for t0 in (0.0, 0.16):
        u = np.maximum(t - t0, 0); y += (t >= t0) * np.exp(-u * 14) * np.sin(2 * np.pi * (55 * u + 6 * (1 - np.exp(-u * 18))))
    f = 110 * 2 ** (np.clip(t / 0.55, 0, 1) * 2); fa = np.cumsum(f) / HZ; s = 2 * (fa % 1) - 1
    y += 0.35 * s * np.clip(t / 0.5, 0, 1) * (t < 0.55)
    e = (t >= 0.55) * np.exp(-np.maximum(t - 0.55, 0) * 2.6)
    for n in (220.0, 277.2, 329.6, 440.0): y += 0.22 * e * (np.sign(np.sin(2 * np.pi * n * t)) * 0.5 + np.sin(2 * np.pi * n * 1.003 * t) * 0.5)
    u = np.arange(int(0.55 * HZ)) / HZ; r = np.convolve(rng.standard_normal(len(u)), np.ones(5) / 5, 'same')
    z = np.exp(-u * 9) * np.sin(2 * np.pi * (48 * u + 5 * (1 - np.exp(-u * 25)))) + 1.3 * r * np.exp(-u * 13)
    P = []
    for x in (y, z):
        x = np.tanh(1.8 * x / np.abs(x).max()); g = np.linspace(1, 0, 320); x[-320:] *= g; P.append(pcm(x))
    return P


def main():
    ap = argparse.ArgumentParser(description='un V8 sintetizado (BSFX.DAT)'); ap.add_argument('salida'); ap.add_argument('--wav', action='store_true')
    a = ap.parse_args(); rng = np.random.default_rng(SEMILLA)
    arr = np.concatenate([motor(0.1, 0.25, rng, 0.2, 900) * np.linspace(0, 1, int(0.25 * HZ)), motor(900, 0.6, rng, 0.9, 2600), motor(2600, 1.2, rng, 0.4, 850)])
    m = [arr, bucle(CAPAS_RPM['medio'], rng, 0.7), motor(1800, 2.3, rng, 1.0, 5200), motor(4200, 2.4, rng, 0.0, 1400),
         bucle(CAPAS_RPM['ralenti'], rng, 0.3), bucle(CAPAS_RPM['alto'], rng, 0.9)]
    for k in (0, 2, 3):                                            # (las sueltas: entrada y salida de 20 ms)
        f = int(0.02 * HZ); r = np.linspace(0, 1, f); m[k][:f] *= r; m[k][-f:] *= r[::-1]
    P = [pcm(x) for x in m]
    import delorean_sonido as ds
    os.makedirs(a.salida, exist_ok=True)
    with open(os.path.join(a.salida, 'BSFX.DAT'), 'wb') as f: f.write(ds.empaqueta(P))
    A = ariete(np.random.default_rng(SEMILLA + 1))
    with open(os.path.join(a.salida, 'BARIE.DAT'), 'wb') as f: f.write(ds.empaqueta(A))
    print('BARIE.DAT: %s' % ', '.join('%.2f s' % (len(p) / HZ) for p in A))
    if a.wav:
        P = P + A
        for k, (n, p) in enumerate(zip(('arranque', 'medio', 'acelera', 'retencion', 'ralenti', 'alto', 'ariete', 'golpe'), P)):
            with wave.open(os.path.join(a.salida, 'v8_%d_%s.wav' % (k, n)), 'wb') as w:
                w.setnchannels(1); w.setsampwidth(2); w.setframerate(HZ); w.writeframes(p.tobytes())
    print('BSFX.DAT: %d bytes; %s' % (os.path.getsize(os.path.join(a.salida, 'BSFX.DAT')), ', '.join('%.2f s' % (len(p) / HZ) for p in P)))


if __name__ == '__main__':
    main()
