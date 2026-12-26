#!/usr/bin/env python3
"""vaina_compara.py dir_a [dir_b ...]: (Rev 2.15.50, docs/VAINA.md) compara la conduccion de varias pasadas de la misma prueba
(tools/prueba/vaina.sh o vaina_deriva.sh, binario -DPRUEBA_VAINA: lineas "VNC" cada 0,1 s con s, x, km/h, volante, deriva,
derrape, choque, fuera y choque fisico) y los momentos de giros.txt: punta, tiempo de 0 a 100 y de 0 a 200 km/h, km/h
minimos y deriva maxima en cada giro, cuadros con el derrape de OutRun, choques y muestras fuera del asfalto. Una fila por
carpeta (la vaina y la referencia, -DPRUEBA_VAINA_FERRARI: deben salir iguales salvo el trafico, que cambia cada vez)."""
import os, sys

def lee(d):
    L = open(os.path.join(d, 'flycast.txt'), 'rb').read().decode('latin1').splitlines(); v = []
    for i, l in enumerate(L):
        k = l.find('VNC ')
        if k < 0 or (k and l[k - 1] != ' '): continue
        try: x = [int(t) for t in l[k + 4:].split()]
        except ValueError: continue
        if len(x) == 9: v.append((i + 1, x))
    ev = []
    if os.path.isfile(os.path.join(d, 'giros.txt')):
        for l in open(os.path.join(d, 'giros.txt')):
            p = l.split()
            if p: ev.append((' '.join(p[:-1]), int(p[-1])))
    return v, ev

def mide(d):
    v, ev = lee(d)
    if not v: return None
    kmh = [x[2] for _, x in v]
    t0 = next((i for i, k in enumerate(kmh) if k > 0), 0)
    t100 = next((i for i, k in enumerate(kmh) if k >= 100), None); t200 = next((i for i, k in enumerate(kmh) if k >= 200), None)
    r = {'punta': max(kmh), '0-100 s': None if t100 is None else (t100 - t0) * 0.1, '0-200 s': None if t200 is None else (t200 - t0) * 0.1,
         'derrape (muestras)': sum(1 for _, x in v if x[5]), 'choque (muestras)': sum(1 for _, x in v if x[6] or x[8] > 0),
         'fuera (muestras)': sum(1 for _, x in v if x[7]), 'deriva max': max(abs(x[4]) for _, x in v) / 10.0}
    giros = []
    for j, (nom, ln) in enumerate(ev):
        if nom.startswith('SUELTA'): continue
        fin = next((l for n, l in ev[j + 1:] if n.startswith('SUELTA')), None)
        if fin is None: continue
        w = [x for l, x in v if ln <= l <= fin + 30]
        if w: giros.append('%s: min %d km/h, deriva %.1f' % (nom, min(x[2] for x in w), max(abs(x[4]) for x in w) / 10.0))
    return r, giros

def main():
    for d in sys.argv[1:]:
        m = mide(d)
        if m is None: print('%s: sin lineas VNC' % d); continue
        r, g = m
        print('%s: %s' % (d, ', '.join('%s %s' % (k, '-' if v is None else ('%.1f' % v if isinstance(v, float) else v)) for k, v in r.items())))
        for x in g: print('   ', x)

if __name__ == '__main__':
    main()
