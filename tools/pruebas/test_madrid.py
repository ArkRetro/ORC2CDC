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
    """cada punto de la calzada cae en un poligono de tipo 1 de su celda, tambien fuera de los +-3072 m del original"""
    t = madrid_traza.Traza(); fn = str(tmp_path / 'c.dat'); P = np.array([t.p(s) for s in range(0, madrid_traza.LARGO, 8)]); mx, mz = P[:, 0].min(), P[:, 2].min(); assert mz < -3072 and mx < -3072
    madrid.colision(t, fn, *(max(0, int(np.ceil((-3072 + 120 - q) / 24))) for q in (mz, mx))); h, V, P, G, L = lee(fn); dx, dz = h[10] >> 16, h[10] & 0xFFFF
    for s in range(1, madrid_traza.LARGO - 1, 7):
        for f in (-.8, 0, .8):
            x, _, z = t.p(s, f * t.ancho(s)); cx = int((x + 3072 + 24 * dx) // 24) - h[4]; cz = int((z + 3072 + 24 * dz) // 24) - h[5]; o = G[cz, cx]; assert o, (s, f)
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


def test_longitud_y_glorieta():
    """(R06) 10.500 m, la Puerta de Alcala rodeada de verdad (unos 270 grados seguidos) y ningun tramo pisa a otro"""
    t = madrid_traza.Traza(); assert madrid_traza.LARGO == 10500
    P = np.array([t.p(s) for s in range(0, 10501)]); d = np.linalg.norm(np.diff(P, axis=0), axis=1).sum(); assert abs(d - 10500) < 40, d
    g = np.degrees(np.unwrap([t.rumbo(s) for s in range(0, 1200, 4)])); giro = max(abs(g[i:] - g[i]).max() for i in range(len(g))); assert 255 <= giro <= 285, giro
    Q = P[::10][:, [0, 2]]; W = np.array([t.ancho(s) for s in range(0, 10501, 10)])
    for i in range(0, len(Q), 2):
        j = np.arange(i + 12, len(Q)); k = np.hypot(*(Q[j] - Q[i]).T) if len(j) else np.array([1e9]); assert not len(j) or (k - W[i] - W[j]).min() > 8, i * 10


def test_union_con_palm(tmp_path):
    """la calzada del tunel hasta PALM: seguida, a ras en las dos puntas, con colision en todo su recorrido y marcada como de union"""
    import madrid_union
    t = madrid_union.traza(); assert abs(t.p(0)[1]) < .05 and abs(t.rumbo(t.largo) - t.rumbo(0)) < .01
    y = np.array([t.p(s)[1] for s in range(0, int(t.largo) + 1)]); assert np.abs(np.diff(y)).max() < .16
    fn = str(tmp_path / 'u.dat'); madrid.colision(t, fn, 0, 0, 1); h, V, P, G, L = lee(fn); assert h[8 + 0] > 0
    for s in range(1, int(t.largo) - 1, 7):
        for f in (-.8, 0, .8):
            x, _, z = t.p(s, f * t.ancho(s)); o = G[int((z + 3072) // 24) - h[5], int((x + 3072) // 24) - h[4]]; assert o, (s, f)
            assert any(P[i]['t'] == 1 and dentro(V[P[i]['v']], x, z) for i in L[o + 1:o + 1 + L[o]]), (s, f)


def test_fuentes_del_motor():
    """comun/madrid_fuentes.h es el de esta geometria (MADRID_FUENTES=comun/madrid_fuentes.h tools/madrid.py ...)"""
    import madrid_mon, madrid_mon2
    class Nada:
        noche = False
        def __init__(s): s.fuentes = []
        def __getattr__(s, n): return lambda *a, **k: None
    e = Nada(); t = madrid_traza.Traza(); madrid_mon2.neptuno(e, t, madrid.Marco); madrid_mon.cibeles(e, t, madrid.Marco)
    h = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'comun', 'madrid_fuentes.h')).read(); assert h == madrid.cabecera_fuentes(e.fuentes)


def test_trafico_hasta_el_final():
    """la tabla de trafico propia llega a los 10,5 km (la heredada se quedaba sin coches a los 2,8)"""
    q = madrid.trafico(bytes(644)); r = [struct.unpack_from('<H10B', q, 12 * k) for k in range(8)]; n = [x[0] for x in r].index(0xFFFF)
    assert len(q) == 644 and all(x[3] >= 4 and x[4] >= 10 for x in r[:n]) and r[n - 1][0] > 1200 and [x[0] for x in r[:n]] == sorted(x[0] for x in r[:n])
