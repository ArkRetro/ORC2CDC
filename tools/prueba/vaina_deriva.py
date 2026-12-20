#!/usr/bin/env python3
"""vaina_deriva.py <salida de vaina_deriva.sh> [--csv f]: (Rev 2.15.46, docs/VAINA.md) la deriva de la vaina al corregir
el rumbo, con las lineas "VNF" (cada cuadro) y "VNA" (cada 0,1 s) de un binario -DPRUEBA_VAINA y los momentos de
giros.txt (tools/prueba/vaina_deriva.sh).

Por maniobra, desde que se suelta el volante (la ultima pulsacion) hasta 2 s despues:
  - deriva al soltar y la maxima de la maniobra (grados; deriva = morro - velocidad);
  - enderezado: s hasta que la deriva queda por debajo de 1,5 grados durante 0,2 s seguidos;
  - sobrepaso: la deriva maxima del signo contrario a la de al soltar (grados); eses: cambios de signo de la deriva
    (de mas de 1 grado) y vaivenes de guinada: cambios de signo del giro del morro de mas de 0,15 rad/s;
  - derrape de OutRun (cuadros con el temporizador) y salidas de la calzada (muestras VNA fuera) y perdida (%)."""
import os, sys, math

F = 's x a mor der w giro temp kmh via lat'.split()
N_VNF, N_VNA = len(F), 18                # campos de las lineas VNF y VNA (demo/main.c vaina_carrera)
S, X, A, MOR, DER, W, GIRO, TEMP, KMH, VIA, LAT = range(11)


def lee(d):
    L = open(os.path.join(d, 'flycast.txt'), 'rb').read().decode('latin1').splitlines()
    vnf, vna = [], []
    for i, l in enumerate(L):
        for tag, dst, n in ((' VNF ', vnf, N_VNF), (' VNA ', vna, N_VNA)):
            k = l.find(tag[1:])
            if k >= 0 and (k == 0 or l[k - 1] == ' '):
                # (Rev 2.15.48) la consola serie de Flycast corta a veces una linea (o la junta con la siguiente): solo las
                # que traen todos sus campos y enteros; las demas se ignoran
                try: v = [int(x) for x in l[k + 4:].split()]
                except ValueError: continue
                if len(v) == n: dst.append((i + 1, v))
    ev = []
    for l in open(os.path.join(d, 'giros.txt')):
        p = l.split()
        if p: ev.append((p[0], p[1:-1], int(p[-1])))
    return vnf, vna, ev


def mide(d):
    vnf, vna, ev = lee(d)
    if not vnf: return None
    out = []
    for k, (tipo, args, ln) in enumerate(ev):
        if tipo in ('SUELTA',): continue
        sl = next((e[2] for e in ev[k + 1:] if e[0] == 'SUELTA'), None)
        if sl is None: continue
        fin = sl + 10 ** 9
        man = [v for l, v in vnf if ln <= l <= sl]
        des = [v for l, v in vnf if l > sl][:120]
        if not man or len(des) < 30: continue
        # la consola va con retraso respecto a las marcas: el volante se suelta de verdad tras el ultimo cuadro con giro
        # de los 1,5 s siguientes a la marca
        des = [v for l, v in vnf if l > sl][:240]
        i0 = max([i + 1 for i, v in enumerate(des[:90]) if abs(v[GIRO]) > 2] or [0])
        man = man + des[:i0]; des = des[i0:i0 + 120]
        d0 = des[0][DER] / 1000.0
        dmax = max(abs(v[DER]) for v in man + des) * 0.0573
        t_end = None
        for i in range(len(des) - 12):
            if all(abs(des[j][DER]) < 26 for j in range(i, i + 12)): t_end = i / 60.0; break
        sg = 1 if d0 >= 0 else -1
        sob = max(0.0, max(-sg * v[DER] for v in des) * 0.0573) if abs(d0) > 0.004 else max(abs(v[DER]) for v in des) * 0.0573
        eses, ult = 0, 0
        for v in des:
            s = 1 if v[DER] > 17 else -1 if v[DER] < -17 else 0
            if s and ult and s != ult: eses += 1
            if s: ult = s
        gv, ult = 0, 0
        for v in des:
            s = 1 if v[W] > 150 else -1 if v[W] < -150 else 0
            if s and ult and s != ult: gv += 1
            if s: ult = s
        nder = sum(1 for v in man + des if v[TEMP] > 0)
        a_ = [v for l, v in vna if ln - 20 <= l <= sl + 4000]
        sal = sum(1 for v in a_ if v[4] and (v[1] < v[2] or v[1] > v[3]))
        v0 = man[0][KMH]; vmin = min(v[KMH] for v in man + des[:60])
        out.append(dict(m='%s %s' % (tipo, ' '.join(args)), d0=d0 * 57.3, dmax=dmax, t=t_end, sob=sob, eses=eses, der=nder,
                        gv=gv, sal=sal, perd=100.0 * (v0 - vmin) / max(v0, 1), v0=v0))
    return out


def tabla(f):
    o = ['| Maniobra | km/h | deriva al soltar | deriva max | enderezado (s) | sobrepaso | eses | vaivenes de guinada | derrape (cuadros) | salidas | perdida |',
         '|---|---|---|---|---|---|---|---|---|---|---|']
    for r in f:
        o.append('| %s | %d | %+.1f | %.1f | %s | %.1f | %d | %d | %d | %d | %.1f %% |' % (r['m'], r['v0'], r['d0'], r['dmax'],
                 '>1,8' if r['t'] is None else '%.2f' % r['t'], r['sob'], r['eses'], r['gv'], r['der'], r['sal'], r['perd']))
    return '\n'.join(o)


if __name__ == '__main__':
    r = mide(sys.argv[1])
    if r is None: print('sin lineas VNF'); sys.exit(1)
    print(tabla(r))
    if '--csv' in sys.argv:
        vnf, _, ev = lee(sys.argv[1])
        with open(sys.argv[sys.argv.index('--csv') + 1], 'w') as fo:
            fo.write('linea ' + ' '.join(F) + '\n')
            for l, v in vnf: fo.write('%d %s\n' % (l, ' '.join(map(str, v))))
