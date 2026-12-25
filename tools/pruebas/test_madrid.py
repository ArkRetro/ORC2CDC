"""MADRID DREAM (tools/madrid.py): la colision y la ruta, sin datos de ningun disco"""
import os, struct, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import madrid, madrid_traza


def lee(fn):
    b = open(fn, 'rb').read(); assert b[:4] == b'COL1'; h = struct.unpack_from('<12I', b, 4); al = lambda n: (n + 3) & ~3; o = 52
    V = np.frombuffer(b, '<f4', h[1] * 3, o).reshape(-1, 3); o += 12 * h[1] + 12 * h[2]
    P = np.frombuffer(b, np.dtype([('v', '<u2', 4), ('t', 'u1'), ('f', 'u1'), ('nb', '<u2'), ('no', '<u2')]), h[0], o); o += al(14 * h[0]) + al(8 * h[3])
    G = np.frombuffer(b, '<u2', h[6] * h[7], o).reshape(h[7], h[6]); o += al(2 * h[6] * h[7]); return h, V, P, G, np.frombuffer(b, '<u2', h[8], o)


def dentro(q, x, z):
    c = [(q[(i + 1) % 4][0] - q[i][0]) * (z - q[i][2]) - (q[(i + 1) % 4][2] - q[i][2]) * (x - q[i][0]) for i in range(4)]
    return min(c) >= -1e-2 or max(c) <= 1e-2


def test_colision_en_toda_la_ruta(tmp_path):
    """cada punto de la calzada cae en un poligono de tipo 1 de su celda, tambien pasados los 3072 m del original"""
    t = madrid_traza.Traza(); fn = str(tmp_path / 'c.dat'); zmin = min(t.p(s)[2] for s in range(0, madrid_traza.LARGO, 8)); assert zmin < -3072
    madrid.colision(t, fn, max(0, int(np.ceil((-3072 + 120 - zmin) / 24)))); h, V, P, G, L = lee(fn)
    for s in range(1, madrid_traza.LARGO - 1, 7):
        for f in (-.8, 0, .8):
            x, _, z = t.p(s, f * t.ancho(s)); cx = int((x + 3072) // 24) - h[4]; cz = int((z + 3072 + 24 * h[10]) // 24) - h[5]; o = G[cz, cx]; assert o, (s, f)
            assert any(P[i]['t'] == 1 and dentro(V[P[i]['v']], x, z) for i in L[o + 1:o + 1 + L[o]]), (s, f)


def test_ruta():
    t = madrid_traza.Traza(); R = madrid.ruta(t); assert R.shape[1] == 55 and np.isfinite(R).all()
    assert np.abs(np.hypot(*np.diff(R[:-1, [0, 2]], axis=0).T) - 4).max() < .05


def test_visibilidad_guardada():
    """madrid_vis.bin: dos bloques enteros, cada uno con sus secciones completas"""
    import zlib
    b = open(madrid.VIS, 'rb').read(); o = n = 0
    while o < len(b):
        ni, nl, nm, nz = struct.unpack_from('<4I', b, o + 32); q = zlib.decompress(b[o + 48:o + 48 + nz]); assert len(q) == 4 * ni + nl + 2 * nm
        ini = np.frombuffer(q, '<u4', ni); assert ini[-1] == nl and (np.diff(ini.astype(int)) >= 0).all() and np.frombuffer(q, '<u2', nm, 4 * ni + nl).max() < ni - 1; o += 48 + nz; n += 1
    assert o == len(b) and n == 2
