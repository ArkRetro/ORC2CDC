#!/usr/bin/env python3
"""(Rev 2.15.43) Revision de la geometria de un coche ORD7 generado (pensada para el Firebird, COCHE12 / COCHE12L; vale
para cualquier COCHEnn.DAT de tools/conv_stl_coche.py), con las comprobaciones del Ecto-1 generalizadas:

  python3 -I tools/coche_revisa.py COCHE12.DAT [COCHE12L.DAT ...] [--tol 0.01]

  - flotantes: la de tools/ecto1_flotantes.py (trozos conexos que no tocan el grupo mayor a menos de tol) sobre los
    triangulos con area de las piezas que no se mueven aparte: sin lo aditivo (escaner, luces), sin las ruedas y sus
    bujes (piezas 4 a 11 de ANI1), sin la sombra plana (pieza 12: va al suelo) ni el habitaculo de la vista interior (pieza 13). De cada uno, la pieza y el color;
  (las normales invertidas no se ven en el ORD7, que no guarda normales: la luz va horneada en el color; una cara del
  reves sale negra y la encuentra tools/ecto1_rendijas.py como "mancha", que vale tambien para este coche);
  - astillas: triangulos de mas de ASTILLA_L de lado con un angulo menor de ASTILLA_ANG grados (los abanicos de un
    colapso mal acabado, que parpadean con la luz).
Codigo de salida 1 si hay algo flotando o en astilla."""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import argparse

import numpy as np

import ecto1_flotantes as ef

TOL = .010
FUERA = (4, 5, 6, 7, 8, 9, 10, 11, 12, 13)
ASTILLA_L, ASTILLA_ANG = .06, 1.5


def triangulos(modelo):
    """(T (n,3,3), I (n,) indice de malla) de lo que cuenta"""
    T, I = [], []
    v = modelo['v']
    for k, m in enumerate(modelo['mall']):
        a, n, tex, nodo = m[4], m[5], m[6], m[7]
        p = (nodo >> 8) & 255
        if p in FUERA or n < 3 or (tex >= 0 and modelo['tex'][tex][2] & 0x400):
            continue
        P = np.column_stack((v['x'][a:a + n], v['y'][a:a + n], v['z'][a:a + n])).astype(float)
        if 0 < p < 12:
            P = P + modelo['pz'][p, :3]
        t = np.stack((P[:-2], P[1:-1], P[2:]), axis=1)
        t[1::2] = t[1::2][:, (1, 0, 2)]                         # (tira: los impares van al reves)
        T.append(t)
        I.append(np.full(n - 2, k))
    T, I = np.concatenate(T), np.concatenate(I)
    ok = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1) > 1e-10
    return T[ok], I[ok]


def astillas(T):
    """indices de los triangulos largos y casi sin angulo"""
    e = [T[:, 1] - T[:, 0], T[:, 2] - T[:, 1], T[:, 0] - T[:, 2]]
    L = np.stack([np.linalg.norm(x, axis=1) for x in e], 1)
    area2 = np.linalg.norm(np.cross(e[0], -e[2]), axis=1)
    # el angulo menor: el opuesto al lado menor; sen = 2 area / (producto de los otros dos)
    o = np.sort(L, 1)
    s = np.clip(area2 / np.maximum(o[:, 1] * o[:, 2], 1e-12), 0, 1)
    ang = np.degrees(np.arcsin(s))
    return np.flatnonzero((o[:, 2] > ASTILLA_L) & (ang < ASTILLA_ANG))


def revisa(ruta, tol=None, dice=print):
    from conv_stl_coche import lee_ord7
    m = lee_ord7(ruta)
    T, I = triangulos(m)
    if tol is None:
        tol = TOL * (.76 if not ruta.upper().endswith('L.DAT') else 1.0)
    fl = ef.flotantes(T, tol)
    ast = astillas(T)
    dice('%s: %d triangulos, %d piezas flotan, %d astillas' % (ruta, len(T), len(fl), len(ast)))
    for c, t, n, h in fl:
        dice('  flota: centro (%.3f, %.3f, %.3f) m, tamano %.3f x %.3f x %.3f, %d triangulos, hueco %.1f cm' % (*c, *t, n, 100 * h))
    for nombre, idx in (('astilla', ast),):
        if not len(idx):
            continue
        mm = np.unique(I[idx])
        for k in mm[:20]:
            s = idx[I[idx] == k]
            c = T[s].reshape(-1, 3).mean(0)
            dice('  %s: malla %d (pieza %d), %d triangulos, hacia (%.3f, %.3f, %.3f)' % (nombre, k, (m['mall'][k][7] >> 8) & 255, len(s), *c))
    return fl, ast


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('dat', nargs='+')
    ap.add_argument('--tol', type=float)
    a = ap.parse_args()
    malo = 0
    for r in a.dat:
        fl, ast = revisa(r, a.tol)
        malo |= bool(len(fl) or len(ast))
    sys.exit(1 if malo else 0)


if __name__ == '__main__':
    main()
