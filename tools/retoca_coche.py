#!/usr/bin/env python3
"""(Rev 2.15.78) Termina un coche ORD7 retocado a mano (la revision estetica R1 del autor) contra el coche del que salio:

  python3 -I tools/retoca_coche.py <original.DAT> <retocado.DAT> <salida.DAT>

Los dos tienen las mismas mallas y vertices; el retoque mueve vertices y cambia colores y texturas. Faltaban dos cosas que el juego
no saca de los vertices:
  - las normales del reflejo (tabla de CEX2, mallas de tipo 2): seguian siendo las de la forma de antes. Cada una gira lo mismo que
    ha girado la superficie en su punto (media por area de las caras de la pieza que tocan el punto y miran como la normal: las
    aristas vivas se conservan). La luz horneada (el byte alto) no se toca;
  - el color de las luces animadas (bloque KIT1): en carrera el juego no usa el del vertice, sino los de esa tabla. Donde el
    apagado era el color de antes de la malla, pasa a ser el retocado. El encendido no cambia."""
import os
import struct
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np

from conv_stl_coche import lee_ord7

GIRO_MIN = 0.5                           # grados: por debajo se queda la normal de antes
ARISTA = 0.5                             # coseno: una cara que mira a mas de 60 grados de la normal no cuenta


def _sitio_cex(b):
    nm, nv, _, _, nt = struct.unpack_from('<5I', b, 4); return 56 + 24 * nt + 32 * nm + 24 * nv


def _puntos(m): return np.stack([m['v'][a] for a in 'xyz'], 1).astype(np.float64)


def normales(A, B):
    """(tabla de normales nueva, giros en grados de cada una) del retocado B con la forma de A de partida"""
    PA, PB = _puntos(A), _puntos(B); caras = {}
    clave = lambda pz, i: (pz,) + tuple(np.round(PA[i], 4))
    for q in A['mall']:
        pz = (q[7] >> 8) & 255
        for i in range(q[4], q[4] + q[5] - 2):
            t = [i, i + 1, i + 2]; na, nb = (np.cross(P[t[1]] - P[t[0]], P[t[2]] - P[t[0]]) for P in (PA, PB))
            if np.linalg.norm(na) < 1e-8 or np.linalg.norm(nb) < 1e-8: continue
            for c in {clave(pz, j) for j in t}: caras.setdefault(c, []).append((na, nb))
    vd = B['vd'].copy(); giro = np.zeros(len(vd))
    for k, q in enumerate(A['mall']):
        e = A['esp'].get(k)
        if not e or e[0] != 2: continue
        pz = (q[7] >> 8) & 255
        for i in range(q[5]):
            w = int(vd[e[3] + i]); n = np.array([(w >> s) & 255 for s in (0, 8, 16)], np.uint8).view(np.int8).astype(float); l = np.linalg.norm(n)
            f = caras.get(clave(pz, q[4] + i))
            if l < 1 or not f: continue
            u = n / l; sa, sb = np.zeros(3), np.zeros(3)
            for na, nb in f:
                c = na @ u / np.linalg.norm(na)
                if abs(c) >= ARISTA: sa += np.sign(c) * na; sb += np.sign(c) * nb
            la, lb = np.linalg.norm(sa), np.linalg.norm(sb)
            if la < 1e-9 or lb < 1e-9: continue
            a, b = sa / la, sb / lb; v = np.cross(a, b); c = float(a @ b); g = np.degrees(np.arctan2(np.linalg.norm(v), c))
            if g < GIRO_MIN or c <= -0.9: continue
            r = u * c + np.cross(v, u) + v * (v @ u) / (1 + c)       # (Rodrigues: el giro minimo de a a b)
            r = np.clip(np.rint(r / np.linalg.norm(r) * l), -127, 127).astype(np.int8).view(np.uint8)
            vd[e[3] + i] = (w & 0xFF000000) | int(r[0]) | int(r[1]) << 8 | int(r[2]) << 16; giro[e[3] + i] = g
    return vd, giro


def luces(A, B, b):
    """b (bytearray del retocado) con el color apagado de KIT1 al dia; devuelve cuantas mallas"""
    o = _sitio_cex(b); fin = len(b) - len(B['blob']); i = bytes(b[o:fin]).find(b'KIT1'); n = 0
    if i < 0: return 0
    i += o; nk = struct.unpack_from('<I', b, i + 12)[0]
    for j in range(nk):
        k, _, _, off = struct.unpack_from('<4I', b, i + 36 + 16 * j); q = A['mall'][k]; s = slice(q[4], q[4] + q[5])
        ca, cb = set(A['v']['c'][s].tolist()), set(B['v']['c'][s].tolist())
        if ca == {off} and len(cb) == 1 and ca != cb: struct.pack_into('<I', b, i + 36 + 16 * j + 12, cb.pop()); n += 1
    return n


def termina(ra, rb):
    A, B = lee_ord7(ra), lee_ord7(rb)
    with open(rb, 'rb') as f: b = bytearray(f.read())
    if [q[4:] for q in A['mall']] != [q[4:] for q in B['mall']] or len(A['vd']) != len(B['vd']): raise SystemExit('%s y %s no tienen las mismas mallas' % (ra, rb))
    vd, g = normales(A, B); w = struct.unpack_from('<5I', b, _sitio_cex(b) + 4); o = _sitio_cex(b) + 24 + 32 * w[1] + 20 * w[2]
    if bytes(b[o:o + 4 * w[3]]) != B['vd'].tobytes(): raise SystemExit('%s: la tabla de normales no esta en su sitio' % rb)
    b[o:o + 4 * w[3]] = vd.tobytes()
    n = luces(A, B, b)
    return bytes(b), g, n


def main(a):
    if len(a) != 3: sys.exit(__doc__)
    b, g, n = termina(a[0], a[1])
    with open(a[2], 'wb') as f: f.write(b)
    print('%s: %d de %d normales del reflejo giradas (hasta %.1f grados), %d luces animadas con el color nuevo' % (os.path.basename(a[2]), int((g > 0).sum()), len(g), g.max() if len(g) else 0, n))


if __name__ == '__main__': main(sys.argv[1:])
