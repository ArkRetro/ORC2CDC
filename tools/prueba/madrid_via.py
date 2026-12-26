#!/usr/bin/env python3
"""madrid_via.py SEG66.DAT: nada pisa la calzada de MADRID DREAM (Rev 2.15.83). Muestrea todos los triangulos y avisa de los que
quedan a menos de 5,5 m de alto y dentro de los carriles. Sale con 1 si hay alguno."""
import os, sys
import numpy as np
A = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [A, os.path.dirname(os.path.abspath(__file__))]
import madrid_traza


def mide(f, t=None, bajo=.12, alto=5.5, paso=2.0):
    """{(tramo de 20 m, textura): [muestras, y minima, y maxima]} sobre la calzada"""
    from sombra_ruta import Ord7
    t = t or madrid_traza.Traza(); m = Ord7(open(f, 'rb').read()); mal = {}
    ss = np.arange(-t.atras, t.largo, 1.0); E = np.array([t.p(s) for s in ss]); W = np.array([t.ancho(s) for s in ss])
    # rejilla de 1 m con el punto del eje mas cercano: la busqueda es una lectura de tabla
    o = E[:, [0, 2]].min(0) - 30; tam = np.ceil(E[:, [0, 2]].max(0) + 30 - o).astype(int); eje = np.full(tam, -1, np.int32); dis = np.full(tam, 1e9, np.float32)
    v = np.arange(-24, 25); vx, vz = [q.ravel() for q in np.meshgrid(v, v)]
    for i, p in enumerate(E):
        x = (p[0] - o[0] + vx).astype(int); z = (p[2] - o[1] + vz).astype(int); d = np.hypot(x + .5 + o[0] - p[0], z + .5 + o[1] - p[2]); k = d < dis[x, z]; dis[x[k], z[k]] = d[k]; eje[x[k], z[k]] = i
    for q in m.mallas[(m.mallas['nodo'] >= -100) & (m.mallas['n'] > 2)]:
        V = m.verts['p'][int(q['v0']):int(q['v0']) + int(q['n'])]; T = np.stack([V[:-2], V[1:-1], V[2:]], 1)
        L = max(np.linalg.norm(T[:, 1] - T[:, 0], axis=1).max(), np.linalg.norm(T[:, 2] - T[:, 0], axis=1).max()); n = min(60, max(1, int(np.ceil(L / paso))))
        g = np.array([(i / n, j / n) for i in range(n + 1) for j in range(n + 1 - i)]); P = (T[:, None, 0] + (T[:, None, 1] - T[:, None, 0]) * g[None, :, :1] + (T[:, None, 2] - T[:, None, 0]) * g[None, :, 1:]).reshape(-1, 3)
        x = np.floor(P[:, 0] - o[0]).astype(int); z = np.floor(P[:, 2] - o[1]).astype(int); k = (x >= 0) & (z >= 0) & (x < tam[0]) & (z < tam[1]); P = P[k]; i = eje[x[k], z[k]]; k = i >= 0; P = P[k]; i = i[k]
        if not len(P): continue
        h = P[:, 1] - E[i, 1]; k = (np.hypot(P[:, 0] - E[i, 0], P[:, 2] - E[i, 2]) < W[i] - .8) & (h > bajo) & (h < alto)
        for s in np.unique(ss[i[k]] // 20):
            y = h[k][ss[i[k]] // 20 == s]; w = mal.setdefault((int(s) * 20, int(q['tex'])), [0, 99, -99]); w[0] += len(y); w[1] = min(w[1], y.min()); w[2] = max(w[2], y.max())
    return mal


if __name__ == '__main__':
    r = mide(sys.argv[1])
    for (s, x), (n, a, b) in sorted(r.items(), key=lambda q: q[0][0]): print('s %6d  textura %3d  %4d muestras, de %.2f a %.2f m' % (s, x, n, a, b))
    print('%d sitios con algo encima de la calzada' % len(r)); sys.exit(bool(r))
