#!/usr/bin/env python3
"""(Rev 2.15.54) los derrapes de una pasada, de las lineas "VNC" (cada 0,1 s: s, x, km/h, volante, deriva*573, t_derrape,
choque, fuera, t_choque) de un binario -DPRUEBA_VAINA, para cualquier coche (la vaina y la referencia Ferrari,
-DPRUEBA_VAINA_FERRARI): por cada derrape (t_derrape > 0 seguido), km/h al entrar y al salir, perdida, deriva maxima y media
(grados), duracion, vaivenes (cambios de signo de la deriva dentro) y el enderezado (s hasta |deriva| < 3 al salir).
El t_derrape del HUD no se enciende en estas pasadas: el derrape es aqui |deriva| >= UMBRAL grados seguido (sin choque).
Uso: vaina_derrape.py DIR [DIR...] [--csv SALIDA]"""
import sys


def lee(d):
    out = []
    for l in open(d + '/flycast.txt', errors='replace'):
        k = l.find('VNC ')
        if k < 0: continue
        c = l[k + 4:].split()
        if len(c) < 9: continue
        try: out.append([int(x) for x in c[:9]])
        except ValueError: continue
    return out


UMBRAL = 6.0


def en(x): return abs(x[4] / 10.0) >= UMBRAL and x[2] > 40 and not x[6]


def derrapes(v):
    r = []; i = 0; n = len(v)
    while i < n:
        if en(v[i]):
            j = i
            while j < n and en(v[j]): j += 1
            seg = v[i:j]; der = [x[4] / 10.0 for x in seg]
            k = j
            while k < n and abs(v[k][4] / 10.0) >= 3.0 and k - j < 40: k += 1
            sg = [1 if x > 1 else -1 if x < -1 else 0 for x in der]; sg = [x for x in sg if x]
            r.append(dict(kmh0=seg[0][2], kmh1=seg[-1][2], dur=len(seg) / 10.0, dmax=max(abs(x) for x in der),
                          dmed=sum(abs(x) for x in der) / len(der), vaiven=sum(1 for a, b in zip(sg, sg[1:]) if a != b),
                          ender=(k - j) / 10.0, choque=any(x[6] for x in seg) or any(x[6] for x in v[j:k]),
                          fuera=sum(1 for x in seg if x[7])))
            i = j
        else: i += 1
    return r


def main():
    a = sys.argv[1:]; csv = None
    if '--csv' in a: k = a.index('--csv'); csv = a[k + 1]; del a[k:k + 2]
    filas = []
    print('| pasada | derrapes | km/h entrada | perdida | deriva max | deriva media | duracion s | vaivenes | enderezado s | con choque |')
    print('|---|---|---|---|---|---|---|---|---|---|')
    for d in a:
        v = lee(d); r = [x for x in derrapes(v) if x['dur'] >= 0.3]
        if not r: print('| %s | 0 | | | | | | | | |' % d); continue
        m = lambda k: sum(x[k] for x in r) / len(r)
        perd = sum(100.0 * (x['kmh0'] - x['kmh1']) / max(1, x['kmh0']) for x in r) / len(r)
        print('| %s | %d | %.0f | %.1f %% | %.1f | %.1f | %.2f | %.2f | %.2f | %d |' % (d.rstrip('/').split('/')[-1], len(r), m('kmh0'),
              perd, m('dmax'), m('dmed'), m('dur'), m('vaiven'), m('ender'), sum(1 for x in r if x['choque'])))
        for x in r: filas.append((d, x))
    if csv:
        with open(csv, 'w') as f:
            f.write('pasada,kmh0,kmh1,dur,dmax,dmed,vaiven,ender,choque\n')
            for d, x in filas: f.write('%s,%d,%d,%.1f,%.1f,%.1f,%d,%.1f,%d\n' % (d, x['kmh0'], x['kmh1'], x['dur'], x['dmax'], x['dmed'], x['vaiven'], x['ender'], x['choque']))


if __name__ == '__main__':
    main()
