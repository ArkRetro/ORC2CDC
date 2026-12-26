#!/usr/bin/env python3
"""vaina_mide.py <salida de vaina.sh>: (Rev 2.15.45, docs/VAINA.md) las medidas de conduccion de la vaina con las
lineas "VNA" de la consola serie (binario -DPRUEBA_VAINA) y los momentos de giros.txt (tools/prueba/vaina.sh).

Por cada giro de duracion fija (0,3 / 1 / 2 / 3 s a cada lado) y cada derrape, desde que se gira hasta 3 s despues
de soltar:
  - salidas de la calzada: muestras (cada 0,1 s) con el centro de la vaina fuera de la franja de carretera en que va
    (x fuera de [xa, xb]) y el margen minimo al borde;
  - velocidad al girar, la minima y la perdida (%);
  - recuperacion: s desde que se suelta hasta volver a 3 % de la velocidad de antes;
  - golpes de muro (flancos de 'choque');
  - la cabina: desplazamiento maximo (cm, + derecha) y su lado respecto al giro (fuera = al lado contrario del giro),
    angulo maximo, s que tarda en volver a menos de 5 cm tras soltar y vaivenes (cruces de cero en esa vuelta);
  - derrapes que se disparan (muestras con derrape) y s hasta que acaban.
Imprime una tabla en Markdown. Sin las lineas VNA (otro disco), lo dice."""
import os, sys

COL = 'n s x xa xb en kmh giro lat th der derrape fuera choque turbo carga alat'.split()


def lee(d):
    L = open(os.path.join(d, 'flycast.txt'), 'rb').read().decode('latin1').splitlines()
    vna = []
    for i, l in enumerate(L):
        if l.startswith('VNA ') or ' VNA ' in l:
            p = l[l.index('VNA ') + 4:].split()
            try: v = [int(x) for x in p]
            except ValueError: continue
            if len(v) == 18: vna.append((i + 1, v))            # (Rev 2.15.48: las cortadas por la consola serie, fuera)
    ev = []
    for l in open(os.path.join(d, 'giros.txt')):
        p = l.split()
        if p: ev.append((p[0], p[1:-1], int(p[-1])))
    return vna, ev


def tramo(vna, l0, l1):
    return [v for ln, v in vna if l0 <= ln <= l1]


def mide(d):
    vna, ev = lee(d)
    if not vna: return None
    filas = []
    for k, (tipo, args, ln) in enumerate(ev):
        if tipo not in ('GIRO', 'DERRAPE', 'FUERA'): continue
        suelta = next((e[2] for e in ev[k + 1:] if e[0] == 'SUELTA'), ln)
        antes = tramo(vna, ln - 40, ln)
        dur = tramo(vna, ln, suelta); desp = tramo(vna, suelta, suelta + 10 ** 9)[:30]
        todo = dur + desp
        if not todo or not antes: continue
        v0 = antes[-1][5]; lado = -1 if args[0] == 'Left' else 1
        sal = sum(1 for v in todo if v[4] and (v[1] < v[2] or v[1] > v[3]))
        marg = min(min(v[1] - v[2], v[3] - v[1]) for v in todo)
        vmin = min(v[5] for v in todo)
        rec = None
        for i, v in enumerate(desp):
            if v[5] >= v0 * 0.97: rec = i * 0.1; break
        golpes = sum(1 for a, b in zip([antes[-1]] + todo, todo) if b[12] and not a[12])
        lat = [v[7] for v in todo]; imax = max(range(len(lat)), key=lambda i: abs(lat[i])); lmax = lat[imax]
        fuera_ok = lmax * lado < 0                              # al lado contrario del giro
        thmax = max(abs(v[8]) for v in todo) / 10.0
        vuelta = None; cruces = 0
        for i, v in enumerate(desp):
            if i and (v[7] > 0) != (desp[i - 1][7] > 0) and abs(v[7] - desp[i - 1][7]) > 2: cruces += 1
            if vuelta is None and all(abs(w[7]) < 5 for w in desp[i:i + 5]): vuelta = i * 0.1
        nder = sum(1 for v in todo if v[10])
        fin_der = None
        if nder:
            ult = max(i for i, v in enumerate(todo) if v[10]); fin_der = (ult - len(dur)) * 0.1
        filas.append(dict(giro='%s %s %s' % (tipo, args[0], args[1] if len(args) > 1 else ''), v0=v0, vmin=vmin,
                          perdida=100.0 * (v0 - vmin) / max(v0, 1), salidas=sal, margen=marg / 100.0, rec=rec, golpes=golpes,
                          lat=lmax, fuera=fuera_ok, th=thmax, vuelta=vuelta, vaiven=cruces // 2, derrape=nder, fin_der=fin_der))
    return filas


def tabla(filas):
    o = ['| Giro | km/h | min | perdida | salidas | margen (m) | recupera (s) | muro | cabina (cm) | hacia fuera | angulo | vuelve (s) | vaivenes | derrape |',
         '|---|---|---|---|---|---|---|---|---|---|---|---|---|---|']
    for f in filas:
        o.append('| %s | %d | %d | %.1f %% | %d | %.2f | %s | %d | %+d | %s | %.1f | %s | %d | %s |' % (
            f['giro'], f['v0'], f['vmin'], f['perdida'], f['salidas'], f['margen'], '-' if f['rec'] is None else '%.1f' % f['rec'],
            f['golpes'], f['lat'], 'si' if f['fuera'] else 'no', f['th'], '-' if f['vuelta'] is None else '%.1f' % f['vuelta'],
            f['vaiven'], '-' if not f['derrape'] else '%d (%.1f s)' % (f['derrape'] * 0.1, f['fin_der'] or 0)))
    return '\n'.join(o)


if __name__ == '__main__':
    f = mide(sys.argv[1])
    if f is None: print('%s: sin lineas VNA (binario sin -DPRUEBA_VAINA)' % sys.argv[1]); sys.exit(1)
    print(tabla(f))
