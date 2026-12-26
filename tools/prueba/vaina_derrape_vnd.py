#!/usr/bin/env python3
"""(Rev 2.15.55) los derrapes de OutRun (el temporizador d36 > 0) de una pasada, de las lineas "VND" (cada cuadro: volante, gas,
freno, d36, d46, d48, d4a, s4e, guinada mrad/s, km/h, deriva grados x 10) de un binario -DPRUEBA_VAINA -DPRUEBA_DERRAPE_TRAZA, para
cualquier coche. Por derrape: km/h al entrar y perdida, duracion (s), deriva maxima, trompo (|deriva| > 45 grados), vaivenes
de guinada (cambios de signo de mas de 150 mrad/s desde que entra hasta 1 s despues de salir) y el enderezado (s desde que
acaba hasta |deriva| < 3 grados 0,2 s seguidos). Tambien cuenta los toques de freno con el volante girado y en cuantos
arranca. Las medias van sin los derrapes que acaban en un choque (el rebote contra el muro o la grua; ultima columna). Uso: vaina_derrape_vnd.py DIR [DIR...]"""
import sys


def lee(d):
    out = []
    for l in open(d + '/flycast.txt', errors='replace'):
        k = l.find('VND ')
        if k < 0: continue
        c = l[k + 4:].split()
        if len(c) < 11: continue
        try: out.append([int(x) for x in c[:12]] + ([0] if len(c) < 12 else []))
        except ValueError: continue
    return out


def derrapes(v):
    r = []; i = 0; n = len(v)
    while i < n:
        if v[i][3] > 0:
            j = i
            while j < n and v[j][3] > 0: j += 1
            seg = v[i:j]; fin = v[j:j + 60]
            dmax = max(abs(x[10]) for x in seg) / 10.0
            g = [x[8] for x in seg + fin if abs(x[8]) > 150]; sg = [1 if x > 0 else -1 for x in g]
            vai = sum(1 for a, b in zip(sg, sg[1:]) if a != b)
            k = 0; seguidos = 0
            while k < len(fin) and seguidos < 12:
                seguidos = seguidos + 1 if abs(fin[k][10]) < 30 else 0; k += 1
            ender = (k - seguidos) / 60.0 if seguidos >= 12 else None
            r.append(dict(kmh0=seg[0][9], kmh1=seg[-1][9], dur=len(seg) / 60.0, dmax=dmax, trompo=dmax > 45 or any(abs(x[10]) > 450 for x in fin), choque=any(x[11] for x in seg + fin),
                          vai=vai, ender=ender))
            i = j
        else: i += 1
    return r


def main():
    print('| pasada | toques de freno con volante | derrapes | km/h entrada | perdida | duracion s | deriva max | trompos | vaivenes | enderezado s | con choque |')
    print('|---|---|---|---|---|---|---|---|---|---|---|')
    for d in sys.argv[1:]:
        v = lee(d); r = derrapes(v)
        toques = sum(1 for a, b in zip(v, v[1:]) if b[2] > 10 and a[2] <= 10 and abs(b[0]) >= 35)
        if not r: print('| %s | %d | 0 | | | | | | | |' % (d.rstrip('/').split('/')[-1], toques)); continue
        nc = len(r); r = [x for x in r if not x['choque']] or r   # (las medias, sin los derrapes que acaban en un choque)
        m = lambda k: sum(x[k] for x in r) / len(r)
        en = [x['ender'] for x in r if x['ender'] is not None]
        print('| %s | %d | %d | %.0f | %.1f %% | %.2f | %.1f | %d | %.1f | %s | %d |' % (d.rstrip('/').split('/')[-1], toques, nc, m('kmh0'),
              sum(100.0 * (x['kmh0'] - x['kmh1']) / max(1, x['kmh0']) for x in r) / len(r), m('dur'), m('dmax'),
              sum(1 for x in r if x['trompo']), m('vai'), '%.2f' % (sum(en) / len(en)) if en else '-', nc - len(r) if len(r) < nc else sum(1 for x in r if x['choque'])))


if __name__ == '__main__':
    main()
