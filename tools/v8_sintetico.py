#!/usr/bin/env python3
"""v8_sintetico.py: (Rev 2.15.62) un motor V8 SINTETIZADO aqui (sin grabaciones de ningun coche ni juego) para BLOSTE-A: BSFX.DAT en
el formato 'DLS1' de VSFX.DAT (tools/delorean_sonido.py: mono 16 kHz, ADPCM de Yamaha) con las 6 muestras que usa la mezcla por capas
de la demo (demo/main.c vsf_paso, VSF_CAPAS): 0 arranque, 1 capa media (bucle), 2 aceleracion, 3 frenada / retencion, 4 ralenti
(bucle) y 5 capa alta (bucle).

El sonido: un V8 de cigueñal cruzado da cuatro explosiones por vuelta a intervalos desiguales (el "borboteo"): un tren de pulsos a
4 x rpm / 60 Hz con su desfase par / impar, cada pulso un golpe amortiguado (resonancia del escape a ESCAPE_HZ y su doble), mas
un ruido de admision filtrado; todo por un pasa-bajos suave y un limitador (tanh). Los bucles duran BUCLE s con un numero entero de
ciclos de motor (sin salto al empalmar) y un fundido de cola con el principio. Repetible (semilla fija).

Uso: python3 -I tools/v8_sintetico.py <dir de salida> [--wav] [--solo-ariete]"""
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


def turbo(dur=1.9):
    """el turbo del MODO ARIETE (sintetizado): el golpe del encendido, la turbina que sube de 500 a 4300 Hz en 0,9 s con su soplo de aire
    (ruido por un paso banda que la sigue) y el empuje grave; se apaga desde 1,2 s"""
    n = int(dur * HZ); t = np.arange(n) / HZ; rng = np.random.default_rng(SEMILLA + 2)
    k = 1 - np.exp(-t * 3.4); f = 500 + 3800 * k; fa = 2 * np.pi * np.cumsum(f * (1 + 0.004 * np.sin(2 * np.pi * 11 * t))) / HZ
    sube = np.clip(t / 0.45, 0, 1) ** 1.5; baja = np.clip((dur - t) / 0.7, 0, 1) ** 1.3
    silba = (np.sin(fa) + 0.35 * np.sin(0.5 * fa) + 0.2 * np.sin(1.5 * fa)) * sube
    r = rng.standard_normal(n); aire = np.zeros(n); lo = ba = 0.0
    g = 2 * np.sin(np.pi * np.minimum(0.55 * f + 250, 2600) / HZ)     # (filtro de estado: la banda, a la mitad de la turbina)
    for i in range(n): lo += g[i] * ba; ba += g[i] * (r[i] - lo - 0.7 * ba); aire[i] = ba
    fg = np.cumsum(62 + 55 * k) / HZ; grave = np.tanh(2.5 * np.sin(2 * np.pi * fg)) * np.clip(t / 0.15, 0, 1)
    golpe = np.exp(-t * 13) * np.sin(2 * np.pi * (52 * t + 5 * (1 - np.exp(-t * 22))))
    return (0.34 * silba + 0.62 * aire / np.abs(aire).max() * (0.3 + 0.7 * sube) + 0.30 * grave) * baja + 1.1 * golpe


def ariete(rng):
    """BARIE.DAT (demo/main.c MODO ARIETE): 0 la entrada (Rev 2.15.66: turbo(); antes, golpes graves y un acorde de bocina) y 1 el
    golpe a un coche (estallido grave con ruido, 0,55 s)"""
    y = turbo()
    u = np.arange(int(0.55 * HZ)) / HZ; r = np.convolve(rng.standard_normal(len(u)), np.ones(5) / 5, 'same')
    z = np.exp(-u * 9) * np.sin(2 * np.pi * (48 * u + 5 * (1 - np.exp(-u * 25)))) + 1.3 * r * np.exp(-u * 13)
    P = []
    for x in (y, z):
        x = np.tanh(1.8 * x / np.abs(x).max()); g = np.linspace(1, 0, 320); x[-320:] *= g; P.append(pcm(x))
    return P


def main():
    ap = argparse.ArgumentParser(description='un V8 sintetizado (BSFX.DAT)'); ap.add_argument('salida'); ap.add_argument('--wav', action='store_true')
    ap.add_argument('--solo-ariete', action='store_true', help='(Rev 2.15.66) solo BARIE.DAT')
    a = ap.parse_args(); rng = np.random.default_rng(SEMILLA)
    import delorean_sonido as ds
    os.makedirs(a.salida, exist_ok=True)
    if a.solo_ariete:
        b = ds.empaqueta(ariete(np.random.default_rng(SEMILLA + 1)))   # (entero antes de abrir: si falla, el de antes sigue)
        with open(os.path.join(a.salida, 'BARIE.DAT'), 'wb') as f: f.write(b)
        return
    arr = np.concatenate([motor(0.1, 0.25, rng, 0.2, 900) * np.linspace(0, 1, int(0.25 * HZ)), motor(900, 0.6, rng, 0.9, 2600), motor(2600, 1.2, rng, 0.4, 850)])
    m = [arr, bucle(CAPAS_RPM['medio'], rng, 0.7), motor(1800, 2.3, rng, 1.0, 5200), motor(4200, 2.4, rng, 0.0, 1400),
         bucle(CAPAS_RPM['ralenti'], rng, 0.3), bucle(CAPAS_RPM['alto'], rng, 0.9)]
    for k in (0, 2, 3):                                            # (las sueltas: entrada y salida de 20 ms)
        f = int(0.02 * HZ); r = np.linspace(0, 1, f); m[k][:f] *= r; m[k][-f:] *= r[::-1]
    P = [pcm(x) for x in m]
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
